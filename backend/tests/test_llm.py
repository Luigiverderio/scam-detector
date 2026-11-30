import asyncio
import json

import httpx

from app import llm
from app.config import settings
from app.schemas import HeuristicResult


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
        content = json.dumps(
            {
                "risk_score": 92,
                "verdict": "provavel_golpe",
                "scam_type": "Falso Pix",
                "summary": "Mensagem pede Pix urgente em nome de um banco.",
                "red_flags": ["Urgência artificial", "Pedido de Pix"],
                "highlighted_phrases": ["faça o Pix agora"],
                "safe_action": "Não faça o Pix e confira no app oficial do banco.",
            }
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


def test_llm_network_error_falls_back_without_raising(monkeypatch):
    monkeypatch.setattr(settings, "mock_llm", False)
    monkeypatch.setattr(settings, "llm_api_key", "test-key")
    monkeypatch.setattr(llm.httpx, "AsyncClient", _FakeClientTimeout)
    heuristics = _heuristics()

    result = asyncio.run(llm.analyze_with_llm("Faça o Pix agora!", heuristics))

    assert result.analysis_mode == "heuristic_fallback"
    assert result.verdict == "provavel_golpe"
    assert result.extracted_urls == heuristics.extracted_urls
