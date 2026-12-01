import asyncio
import json

import httpx

from app import llm
from app.config import settings
from app.schemas import HeuristicResult, UrlAnalysis


def _heuristics(**overrides) -> HeuristicResult:
    data = {
        "base_score": 85,
        "suggested_scam_type": "Falso Pix",
        "extracted_urls": ["https://pix-seguro.example.com"],
        "extracted_phones": ["+55 11 99999-0000"],
        "red_flags": ["Pedido de Pix com urgência"],
        "highlighted_phrases": ["faça o Pix agora"],
    }
    data.update(overrides)
    return HeuristicResult(**data)


def _llm_payload(**overrides) -> dict:
    payload = {
        "risk_score": 92,
        "verdict": "provavel_golpe",
        "scam_type": "Falso Pix",
        "summary": "Mensagem pede Pix urgente em nome de um banco.",
        "red_flags": ["Urgência artificial", "Pedido de Pix"],
        "highlighted_phrases": ["faça o Pix agora"],
        "safe_action": "Não faça o Pix e confira no app oficial do banco.",
    }
    payload.update(overrides)
    return payload


class _FakeResponse:
    def __init__(self, payload: dict, status_code: int = 200) -> None:
        self._payload = payload
        self.status_code = status_code

    def json(self) -> dict:
        return self._payload


class _FakeClientSuccess:
    def __init__(self, *args, **kwargs) -> None:
        pass

    async def __aenter__(self) -> "_FakeClientSuccess":
        return self

    async def __aexit__(self, *args) -> bool:
        return False

    async def post(self, url, **kwargs) -> _FakeResponse:
        content = json.dumps(_llm_payload())
        return _FakeResponse(
            {"choices": [{"message": {"content": content}}]}, status_code=200
        )


class _FakeClientSafe:
    def __init__(self, *args, **kwargs) -> None:
        pass

    async def __aenter__(self) -> "_FakeClientSafe":
        return self

    async def __aexit__(self, *args) -> bool:
        return False

    async def post(self, url, **kwargs) -> _FakeResponse:
        content = json.dumps(
            _llm_payload(
                risk_score=5,
                verdict="seguro",
                scam_type="Não identificado",
                summary="Mensagem comum entre duas pessoas.",
                red_flags=[],
                highlighted_phrases=[],
                safe_action="Pode responder normalmente.",
            )
        )
        return _FakeResponse(
            {"choices": [{"message": {"content": content}}]}, status_code=200
        )


class _FakeClientTimeout:
    def __init__(self, *args, **kwargs) -> None:
        pass

    async def __aenter__(self) -> "_FakeClientTimeout":
        return self

    async def __aexit__(self, *args) -> bool:
        return False

    async def post(self, url, **kwargs) -> _FakeResponse:
        raise httpx.TimeoutException("timeout simulado")


class _FakeClientReasoning:
    def __init__(self, *args, **kwargs) -> None:
        pass

    async def __aenter__(self) -> "_FakeClientReasoning":
        return self

    async def __aexit__(self, *args) -> bool:
        return False

    async def post(self, url, **kwargs) -> _FakeResponse:
        content = (
            "  raciocínio interno: a mensagem pede Pix urgente, "
            "parece golpe. Passo 1, passo 2.  \n"
            "```json\n"
            f"{json.dumps(_llm_payload(), ensure_ascii=False)}\n"
            "```"
        )
        return _FakeResponse(
            {"choices": [{"message": {"content": content}}]}, status_code=200
        )


class _FakeClientRejectsResponseFormat:
    calls: list[dict] = []

    def __init__(self, *args, **kwargs) -> None:
        type(self).calls = []

    async def __aenter__(self) -> "_FakeClientRejectsResponseFormat":
        return self

    async def __aexit__(self, *args) -> bool:
        return False

    async def post(self, url, **kwargs) -> _FakeResponse:
        payload = kwargs.get("json") or {}
        type(self).calls.append(payload)
        if "response_format" in payload:
            return _FakeResponse({"error": "response_format not supported"}, 400)
        content = json.dumps(_llm_payload())
        return _FakeResponse(
            {"choices": [{"message": {"content": content}}]}, status_code=200
        )


class _FakeClientServerError:
    def __init__(self, *args, **kwargs) -> None:
        pass

    async def __aenter__(self) -> "_FakeClientServerError":
        return self

    async def __aexit__(self, *args) -> bool:
        return False

    async def post(self, url, **kwargs) -> _FakeResponse:
        return _FakeResponse({"error": "boom"}, status_code=500)


def test_mock_llm_returns_heuristic_fallback(monkeypatch):
    monkeypatch.setattr(settings, "mock_llm", True)
    heuristics = _heuristics(base_score=85)

    result = asyncio.run(llm.analyze_with_llm("Faça o Pix agora!", heuristics))

    assert result.analysis_mode == "heuristic_fallback"
    assert result.verdict == "provavel_golpe"
    assert result.risk_score == 85
    assert result.extracted_urls == heuristics.extracted_urls


def test_llm_success_uses_llm_mode_and_preserves_urls(monkeypatch):
    monkeypatch.setattr(settings, "mock_llm", False)
    monkeypatch.setattr(settings, "llm_api_key", "test-key")
    monkeypatch.setattr(llm.httpx, "AsyncClient", _FakeClientSuccess)
    heuristics = _heuristics()

    result = asyncio.run(llm.analyze_with_llm("Faça o Pix agora!", heuristics))

    assert result.analysis_mode == "llm"
    assert result.risk_score == 92
    assert result.verdict == "provavel_golpe"
    assert result.scam_type == "Falso Pix"
    assert result.safe_action
    assert "https://pix-seguro.example.com" in result.extracted_urls
    assert "+55 11 99999-0000" in result.extracted_phones


def test_llm_nao_descarta_numero_errado_como_seguro(monkeypatch):
    monkeypatch.setattr(settings, "mock_llm", False)
    monkeypatch.setattr(settings, "llm_api_key", "test-key")
    monkeypatch.setattr(llm.httpx, "AsyncClient", _FakeClientSafe)
    heuristics = _heuristics(
        base_score=30,
        suggested_scam_type="Golpe do Número Errado / Engajamento",
        red_flags=["Abertura por falso 'número errado' com elogio"],
        wrong_number_scam=True,
    )

    result = asyncio.run(
        llm.analyze_with_llm(
            "Oi! Acho que peguei o número errado. Podemos conversar?",
            heuristics,
        )
    )

    assert result.analysis_mode == "llm"
    assert result.risk_score == 30
    assert result.verdict == "suspeito"
    assert "número errado" in result.summary.lower()
    assert "não envie" in result.safe_action.lower()


def test_llm_network_error_falls_back_without_raising(monkeypatch):
    monkeypatch.setattr(settings, "mock_llm", False)
    monkeypatch.setattr(settings, "llm_api_key", "test-key")
    monkeypatch.setattr(llm.httpx, "AsyncClient", _FakeClientTimeout)
    heuristics = _heuristics()

    result = asyncio.run(llm.analyze_with_llm("Faça o Pix agora!", heuristics))

    assert result.analysis_mode == "heuristic_fallback"
    assert result.verdict == "provavel_golpe"
    assert result.extracted_urls == heuristics.extracted_urls


def test_llm_parses_reasoning_block_and_code_fence(monkeypatch):
    monkeypatch.setattr(settings, "mock_llm", False)
    monkeypatch.setattr(settings, "llm_api_key", "test-key")
    monkeypatch.setattr(llm.httpx, "AsyncClient", _FakeClientReasoning)
    heuristics = _heuristics()

    result = asyncio.run(llm.analyze_with_llm("Faça o Pix agora!", heuristics))

    assert result.analysis_mode == "llm"
    assert result.risk_score == 92
    assert result.verdict == "provavel_golpe"
    assert result.scam_type == "Falso Pix"


def test_llm_retries_without_response_format_on_400(monkeypatch):
    monkeypatch.setattr(settings, "mock_llm", False)
    monkeypatch.setattr(settings, "llm_api_key", "test-key")
    monkeypatch.setattr(
        llm.httpx, "AsyncClient", _FakeClientRejectsResponseFormat
    )
    heuristics = _heuristics()

    result = asyncio.run(llm.analyze_with_llm("Faça o Pix agora!", heuristics))

    calls = _FakeClientRejectsResponseFormat.calls
    assert result.analysis_mode == "llm"
    assert result.risk_score == 92
    assert len(calls) == 2
    assert "response_format" in calls[0]
    assert "response_format" not in calls[1]


def test_llm_server_error_falls_back_and_preserves_new_fields(monkeypatch):
    monkeypatch.setattr(settings, "mock_llm", False)
    monkeypatch.setattr(settings, "llm_api_key", "test-key")
    monkeypatch.setattr(llm.httpx, "AsyncClient", _FakeClientServerError)
    heuristics = _heuristics(
        manipulation_tactics=[
            {
                "name": "Urgência",
                "description": "Pressiona a vítima a agir sem pensar.",
            }
        ],
        emergency_steps=[
            "Contate seu banco imediatamente pelo app oficial.",
            "Se houver Pix, solicite o MED ao banco.",
        ],
        family_alert="Atenção, família: possível golpe de Pix. Não cliquem em links.",
    )
    url_analyses = [
        UrlAnalysis(
            url="https://pix-seguro.example.com",
            host="pix-seguro.example.com",
            risk_level="alto",
            flags=["Domínio suspeito", "Imita marca conhecida"],
            impersonated_brand="Banco X",
        )
    ]

    result = asyncio.run(
        llm.analyze_with_llm(
            "Faça o Pix agora!", heuristics, url_analyses=url_analyses
        )
    )

    assert result.analysis_mode == "heuristic_fallback"
    assert result.llm_fallback_reason
    assert "test-key" not in result.llm_fallback_reason
    assert result.manipulation_tactics[0].name == "Urgência"
    assert result.url_analyses[0].url == "https://pix-seguro.example.com"
    assert result.emergency_steps == heuristics.emergency_steps
    assert result.family_alert == heuristics.family_alert


def test_fallback_escalates_score_for_high_risk_url(monkeypatch):
    monkeypatch.setattr(settings, "mock_llm", True)
    heuristics = _heuristics(base_score=40)
    url_analyses = [
        UrlAnalysis(
            url="https://banco-falso.example.com",
            host="banco-falso.example.com",
            risk_level="alto",
            flags=["Domínio suspeito"],
            impersonated_brand="Banco Y",
        )
    ]

    result = asyncio.run(
        llm.analyze_with_llm(
            "Atualize seu cadastro.", heuristics, url_analyses=url_analyses
        )
    )

    assert result.analysis_mode == "heuristic_fallback"
    assert result.risk_score == 65
    assert "Domínio suspeito" in result.red_flags
    assert result.url_analyses[0].impersonated_brand == "Banco Y"
