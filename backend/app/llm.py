import base64
import json
import logging

import httpx

from .config import settings
from .schemas import AnalyzeResponse, HeuristicResult, score_to_verdict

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
    "pré-checagem heurística fornecidos junto com a mensagem como apoio, sem "
    "confiar cegamente neles.\n\n"
    "Regras de resposta:\n"
    "- Responda SOMENTE com um JSON válido, sem markdown e sem cercas ```json.\n"
    "- Use exatamente estas chaves: risk_score, verdict, scam_type, summary, "
    "red_flags, highlighted_phrases, safe_action.\n"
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
    "- Escreva tudo em português do Brasil."
)


def _merge_unique(*lists: list[str]) -> list[str]:
    seen: set[str] = set()
    merged: list[str] = []
    for items in lists:
        for item in items or []:
            if item not in seen:
                seen.add(item)
                merged.append(item)
    return merged


def _strip_code_fences(raw: str) -> str:
    content = raw.strip()
    if content.startswith("```"):
        content = content[3:]
        if content[:4].lower() == "json":
            content = content[4:]
        content = content.strip()
        if content.endswith("```"):
            content = content[:-3]
    return content.strip()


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
    text: str, heuristics: HeuristicResult, has_image: bool = False
) -> AnalyzeResponse:
    risk_score = heuristics.base_score
    red_flags = list(heuristics.red_flags)

    if has_image and not text.strip() and risk_score == 0:
        risk_score = 35
        red_flags.append(
            "A imagem enviada requer análise multimodal, que precisa de uma chave "
            "de LLM configurada para ser avaliada."
        )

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
    )


def _build_user_text(text: str, heuristics: HeuristicResult) -> str:
    signals = {
        "base_score": heuristics.base_score,
        "suggested_scam_type": heuristics.suggested_scam_type,
        "extracted_urls": heuristics.extracted_urls,
        "extracted_phones": heuristics.extracted_phones,
        "red_flags": heuristics.red_flags,
        "highlighted_phrases": heuristics.highlighted_phrases,
    }
    message = text.strip() or "(nenhum texto informado; analise a imagem enviada)"
    return (
        f"Mensagem do usuário:\n{message}\n\n"
        "Sinais da pré-checagem heurística (JSON):\n"
        f"{json.dumps(signals, ensure_ascii=False)}\n\n"
        "Analise a mensagem e a imagem (se houver) e responda SOMENTE com o JSON "
        "no formato exigido."
    )


async def analyze_with_llm(
    text: str,
    heuristics: HeuristicResult,
    image_bytes: bytes | None = None,
    image_mime: str | None = None,
) -> AnalyzeResponse:
    has_image = image_bytes is not None

    if not settings.use_llm:
        return build_fallback_response(text, heuristics, has_image=has_image)

    user_content: list[dict] = [
        {"type": "text", "text": _build_user_text(text, heuristics)}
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
        async with httpx.AsyncClient(timeout=25.0) as client:
            response = await client.post(url, json=payload, headers=headers)

        if response.status_code != 200:
            raise ValueError(f"LLM HTTP status inesperado: {response.status_code}")

        data = response.json()
        raw_content = data["choices"][0]["message"]["content"]
        parsed = json.loads(_strip_code_fences(raw_content))

        risk_score = parsed["risk_score"]
        verdict = parsed.get("verdict")
        if verdict not in ("seguro", "suspeito", "provavel_golpe"):
            verdict = score_to_verdict(risk_score)

        result = AnalyzeResponse.model_validate(
            {
                "risk_score": risk_score,
                "verdict": verdict,
                "scam_type": parsed["scam_type"],
                "summary": parsed["summary"],
                "red_flags": parsed.get("red_flags", []),
                "highlighted_phrases": parsed.get("highlighted_phrases", []),
                "safe_action": parsed["safe_action"],
                "extracted_urls": _merge_unique(
                    parsed.get("extracted_urls", []), heuristics.extracted_urls
                ),
                "extracted_phones": _merge_unique(
                    parsed.get("extracted_phones", []), heuristics.extracted_phones
                ),
                "analysis_mode": "llm",
            }
        )
        return result
    except Exception as exc:  # noqa: BLE001 - nunca deixar a API cair por falha do LLM
        logger.warning("Falha ao analisar via LLM, usando fallback heurístico: %s", exc)
        return build_fallback_response(text, heuristics, has_image=has_image)
