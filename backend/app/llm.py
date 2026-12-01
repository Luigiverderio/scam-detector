import base64
import json
import logging
import re

import httpx

from .config import settings
from .schemas import AnalyzeResponse, HeuristicResult, UrlAnalysis, score_to_verdict

logger = logging.getLogger(__name__)


SYSTEM_PROMPT = (
    "Você é um especialista em cibersegurança e golpes digitais no Brasil. "
    "Sua função é analisar mensagens de texto e/ou imagens (prints) enviadas por "
    "usuários e dizer se elas são seguras, suspeitas ou provavelmente um golpe.\n\n"
    "Considere os golpes mais comuns no Brasil, entre eles: WhatsApp, SMS, e-mail, "
    "Pix, falsa central de banco, golpe do parente/número novo, entrega falsa/Correios, "
    "phishing de conta, boleto falso e falso emprego.\n\n"
    "Analise o texto e, se houver imagem, leia o texto do print e observe também o "
    "remetente, o domínio dos links, erros visuais (logos distorcidos, recortes, "
    "tipografia inconsistente) e o tom de urgência. Use ainda os sinais da "
    "pré-checagem heurística e o resultado da inspeção técnica de URLs fornecidos "
    "junto com a mensagem como apoio, sem confiar cegamente neles.\n\n"
    "Regras de resposta:\n"
    "- Responda SOMENTE com um JSON válido, sem markdown e sem cercas ```json.\n"
    "- Use exatamente estas chaves: risk_score, verdict, scam_type, summary, "
    "red_flags, highlighted_phrases, safe_action, manipulation_tactics, "
    "emergency_steps, family_alert.\n"
    "- risk_score é um inteiro de 0 a 100 (maior = mais perigoso).\n"
    "- verdict deve ser exatamente um destes valores: \"seguro\", \"suspeito\" ou "
    "\"provavel_golpe\".\n"
    "- scam_type é uma string curta com o tipo de golpe (ex.: \"Falso Pix\", "
    "\"Falsa Central do Banco\", \"Golpe do Parente/Número Novo\", \"Entrega Falsa\", "
    "\"Boleto Falso\", \"Falso Emprego\", \"Phishing de Conta\") ou \"Não identificado\".\n"
    "- summary é um resumo claro e objetivo em português do Brasil.\n"
    "- red_flags é uma lista de strings com os sinais de alerta encontrados.\n"
    "- highlighted_phrases é uma lista de strings com os trechos suspeitos da mensagem.\n"
    "- safe_action é uma orientação prática e imediata em português do Brasil.\n"
    "- manipulation_tactics é uma lista de objetos com as chaves \"name\" e "
    "\"description\", descrevendo as táticas de manipulação usadas (ex.: urgência, "
    "autoridade, medo, ganância).\n"
    "- emergency_steps é uma lista de strings curtas com passos de emergência para o "
    "Brasil; quando a mensagem envolver Pix, cite o MED (Mecanismo Especial de "
    "Devolução) e o contato imediato com o banco.\n"
    "- family_alert é uma mensagem curta, em português do Brasil, para alertar "
    "familiares no WhatsApp sobre esse possível golpe.\n"
    "- Escreva tudo em português do Brasil."
)


_THINK_BLOCK_RE = re.compile(
    r"<think(?:ing)?\b[^>]*>.*?</think(?:ing)?\s*>", re.IGNORECASE | re.DOTALL
)
_CODE_FENCE_RE = re.compile(r"```(?:json)?\s*(.*?)\s*```", re.IGNORECASE | re.DOTALL)


def _merge_unique(*lists: list[str]) -> list[str]:
    seen: set[str] = set()
    merged: list[str] = []
    for items in lists:
        for item in items or []:
            if item not in seen:
                seen.add(item)
                merged.append(item)
    return merged


def _extract_json_object(raw: str) -> dict:
    if raw is None:
        raise ValueError("resposta vazia do LLM")

    content = str(raw)
    content = _THINK_BLOCK_RE.sub("", content)

    fence = _CODE_FENCE_RE.search(content)
    if fence:
        content = fence.group(1)

    content = content.strip()

    try:
        parsed = json.loads(content)
    except (json.JSONDecodeError, TypeError):
        start = content.find("{")
        end = content.rfind("}")
        if start == -1 or end <= start:
            raise ValueError("JSON não encontrado na resposta do LLM") from None
        parsed = json.loads(content[start : end + 1])

    if not isinstance(parsed, dict):
        raise ValueError("JSON da resposta do LLM não é um objeto")

    return parsed


def _fallback_summary(verdict: str, scam_type: str) -> str:
    if verdict == "seguro":
        return (
            "A pré-checagem não encontrou sinais relevantes de golpe. A mensagem "
            f"aparenta ser uma comunicação comum ({scam_type})."
        )
    if verdict == "suspeito":
        return (
            f"Foram encontrados sinais de alerta compatíveis com {scam_type}. "
            "A mensagem exige cautela antes de qualquer ação."
        )
    return (
        f"A mensagem apresenta múltiplos indícios de golpe do tipo {scam_type}. "
        "Não interaja nem siga as instruções."
    )


def _fallback_safe_action(verdict: str) -> str:
    if verdict == "seguro":
        return (
            "Confirme o remetente normalmente e, se precisar responder, use apenas "
            "canais oficiais."
        )
    if verdict == "suspeito":
        return (
            "Não clique em links nem pague nada antes de confirmar por um canal "
            "oficial, como o aplicativo do banco ou o telefone da empresa."
        )
    return (
        "Não clique em links, não faça Pix nem transferências. Bloqueie o remetente "
        "e confira a situação apenas no aplicativo oficial do banco ou da empresa."
    )


def build_fallback_response(
    text: str,
    heuristics: HeuristicResult,
    has_image: bool = False,
    channel: str = "whatsapp",
    url_analyses: list[UrlAnalysis] | None = None,
    fallback_reason: str | None = None,
) -> AnalyzeResponse:
    url_analyses = url_analyses or []
    risk_score = heuristics.base_score
    red_flags = list(heuristics.red_flags)

    if has_image and not text.strip() and risk_score == 0:
        risk_score = 35
        red_flags.append(
            "A imagem enviada requer análise multimodal, que precisa de uma chave "
            "de LLM configurada para ser avaliada."
        )

    high_risk_urls = [u for u in url_analyses if u.risk_level == "alto"]
    if high_risk_urls and risk_score < 70:
        risk_score = min(risk_score + 25, 100)
        url_flags = [flag for u in high_risk_urls for flag in (u.flags or [])]
        red_flags = _merge_unique(red_flags, url_flags)

    verdict = score_to_verdict(risk_score)
    scam_type = heuristics.suggested_scam_type

    return AnalyzeResponse(
        risk_score=risk_score,
        verdict=verdict,
        scam_type=scam_type,
        summary=_fallback_summary(verdict, scam_type),
        red_flags=red_flags,
        highlighted_phrases=list(heuristics.highlighted_phrases),
        safe_action=_fallback_safe_action(verdict),
        extracted_urls=list(heuristics.extracted_urls),
        extracted_phones=list(heuristics.extracted_phones),
        analysis_mode="heuristic_fallback",
        channel=channel,
        manipulation_tactics=list(heuristics.manipulation_tactics),
        url_analyses=list(url_analyses),
        extracted_values=list(heuristics.extracted_values),
        emergency_steps=list(heuristics.emergency_steps),
        family_alert=heuristics.family_alert,
        llm_fallback_reason=fallback_reason,
    )


def _build_user_text(
    text: str,
    heuristics: HeuristicResult,
    channel: str = "whatsapp",
    url_analyses: list[UrlAnalysis] | None = None,
) -> str:
    signals = {
        "base_score": heuristics.base_score,
        "suggested_scam_type": heuristics.suggested_scam_type,
        "extracted_urls": heuristics.extracted_urls,
        "extracted_phones": heuristics.extracted_phones,
        "red_flags": heuristics.red_flags,
        "highlighted_phrases": heuristics.highlighted_phrases,
    }
    url_signals = [u.model_dump() for u in (url_analyses or [])]
    message = text.strip() or "(nenhum texto informado; analise a imagem enviada)"
    return (
        f"Canal informado: {channel}\n\n"
        f"Mensagem do usuário:\n{message}\n\n"
        "Sinais da pré-checagem heurística (JSON):\n"
        f"{json.dumps(signals, ensure_ascii=False)}\n\n"
        "Resultado da inspeção técnica de URLs (JSON):\n"
        f"{json.dumps(url_signals, ensure_ascii=False)}\n\n"
        "Analise a mensagem e a imagem (se houver) e responda SOMENTE com o JSON "
        "no formato exigido, incluindo manipulation_tactics, emergency_steps e "
        "family_alert."
    )


def _fallback_reason(exc: Exception) -> str:
    key = settings.llm_api_key
    if isinstance(exc, httpx.TimeoutException):
        reason = "timeout na chamada do LLM"
    elif isinstance(exc, httpx.HTTPError):
        reason = "falha de rede na chamada do LLM"
    elif isinstance(exc, json.JSONDecodeError):
        reason = "JSON inválido na resposta do LLM"
    else:
        message = str(exc).strip()
        if "HTTP status" in message:
            reason = message
        elif "vazio" in message or "content" in message:
            reason = "resposta vazia do LLM"
        elif "JSON" in message:
            reason = "JSON inválido na resposta do LLM"
        else:
            reason = "falha ao processar a resposta do LLM"
    if key and key in reason:
        reason = reason.replace(key, "***")
    return reason


def _normalize_tactics(
    parsed_tactics: list | None, heuristics: HeuristicResult
) -> list[dict]:
    tactics: list[dict] = []
    for item in parsed_tactics or []:
        if isinstance(item, dict) and item.get("name"):
            tactics.append(
                {
                    "name": str(item["name"]),
                    "description": str(item.get("description") or ""),
                }
            )
    if not tactics:
        tactics = [t.model_dump() for t in heuristics.manipulation_tactics]
    return tactics


def _normalize_str_list(value: list | None, default: list[str]) -> list[str]:
    if isinstance(value, list):
        normalized = [str(item) for item in value if str(item).strip()]
        if normalized:
            return normalized
    return list(default)


async def analyze_with_llm(
    text: str,
    heuristics: HeuristicResult,
    image_bytes: bytes | None = None,
    image_mime: str | None = None,
    channel: str = "whatsapp",
    url_analyses: list[UrlAnalysis] | None = None,
) -> AnalyzeResponse:
    has_image = image_bytes is not None
    url_analyses = url_analyses or []

    if not settings.use_llm:
        return build_fallback_response(
            text,
            heuristics,
            has_image=has_image,
            channel=channel,
            url_analyses=url_analyses,
            fallback_reason="LLM desativado (mock ou chave ausente).",
        )

    user_content: list[dict] = [
        {
            "type": "text",
            "text": _build_user_text(text, heuristics, channel, url_analyses),
        }
    ]

    if image_bytes is not None:
        b64 = base64.b64encode(image_bytes).decode("ascii")
        mime = image_mime or "image/png"
        user_content.append(
            {
                "type": "image_url",
                "image_url": {"url": f"data:{mime};base64,{b64}"},
            }
        )

    payload = {
        "model": settings.llm_model,
        "temperature": 0.1,
        "response_format": {"type": "json_object"},
        "messages": [
            {"role": "system", "content": SYSTEM_PROMPT},
            {"role": "user", "content": user_content},
        ],
    }

    url = f"{settings.llm_base_url.rstrip('/')}/chat/completions"
    headers = {"Authorization": f"Bearer {settings.llm_api_key}"}

    try:
        async with httpx.AsyncClient(timeout=35.0) as client:
            response = await client.post(url, json=payload, headers=headers)

            if response.status_code in (400, 422):
                retry_payload = {
                    k: v for k, v in payload.items() if k != "response_format"
                }
                response = await client.post(url, json=retry_payload, headers=headers)

        if response.status_code != 200:
            raise ValueError(f"LLM HTTP status inesperado: {response.status_code}")

        data = response.json()
        raw_content = data["choices"][0]["message"].get("content")
        if not raw_content:
            raise ValueError("resposta vazia do LLM (content ausente)")

        parsed = _extract_json_object(raw_content)

        risk_score = max(0, min(100, int(parsed["risk_score"])))

        brand_imitation = any(u.impersonated_brand for u in url_analyses)
        if brand_imitation or heuristics.base_score >= 70:
            floor = min(heuristics.base_score, 65)
            if risk_score < floor:
                risk_score = floor

        verdict = parsed.get("verdict")
        if verdict not in ("seguro", "suspeito", "provavel_golpe"):
            verdict = score_to_verdict(risk_score)

        scam_type = parsed.get("scam_type") or heuristics.suggested_scam_type
        summary = parsed.get("summary") or _fallback_summary(verdict, scam_type)
        safe_action = parsed.get("safe_action") or _fallback_safe_action(verdict)

        if heuristics.wrong_number_scam and risk_score < 30:
            risk_score = 30
            if verdict == "seguro":
                verdict = "suspeito"
            summary = (
                "A mensagem pode parecer uma conversa comum, mas o padrão de "
                "contato por 'número errado' seguido de elogio e convite para "
                "conversar é usado para ganhar confiança antes de aplicar um "
                "golpe. Trate com cautela."
            )
            safe_action = (
                "Não envie fotos, dados pessoais nem dinheiro. Desconfie de "
                "conversas que começam por engano e bloqueie o contato se ele "
                "insistir."
            )

        manipulation_tactics = _normalize_tactics(
            parsed.get("manipulation_tactics"), heuristics
        )
        emergency_steps = _normalize_str_list(
            parsed.get("emergency_steps"), heuristics.emergency_steps
        )
        family_alert = parsed.get("family_alert") or heuristics.family_alert

        result = AnalyzeResponse.model_validate(
            {
                "risk_score": risk_score,
                "verdict": verdict,
                "scam_type": scam_type,
                "summary": summary,
                "red_flags": _merge_unique(
                    parsed.get("red_flags", []), heuristics.red_flags
                ),
                "highlighted_phrases": _merge_unique(
                    parsed.get("highlighted_phrases", []),
                    heuristics.highlighted_phrases,
                ),
                "safe_action": safe_action,
                "extracted_urls": _merge_unique(
                    parsed.get("extracted_urls", []), heuristics.extracted_urls
                ),
                "extracted_phones": _merge_unique(
                    parsed.get("extracted_phones", []), heuristics.extracted_phones
                ),
                "analysis_mode": "llm",
                "channel": channel,
                "manipulation_tactics": manipulation_tactics,
                "url_analyses": [u.model_dump() for u in url_analyses],
                "extracted_values": _merge_unique(
                    parsed.get("extracted_values", []), heuristics.extracted_values
                ),
                "emergency_steps": emergency_steps,
                "family_alert": family_alert,
                "llm_fallback_reason": None,
            }
        )
        return result
    except Exception as exc:  # noqa: BLE001 - nunca deixar a API cair por falha do LLM
        reason = _fallback_reason(exc)
        logger.warning("Falha ao analisar via LLM, usando fallback heurístico: %s", reason)
        return build_fallback_response(
            text,
            heuristics,
            has_image=has_image,
            channel=channel,
            url_analyses=url_analyses,
            fallback_reason=reason,
        )
