from fastapi import FastAPI, HTTPException, Request
from fastapi.middleware.cors import CORSMiddleware

from app.config import settings
from app.heuristics import run_heuristics
from app.llm import analyze_with_llm
from app.schemas import AnalyzeResponse
from app.url_inspector import inspect_urls

app = FastAPI(title="Scam Detector API", version="2.0.0")

app.add_middleware(
    CORSMiddleware,
    allow_origins=settings.cors_origins_list,
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

ALLOWED_IMAGE_TYPES = {"image/png", "image/jpeg", "image/webp"}
VALID_CHANNELS = {"whatsapp", "sms", "email", "social", "other"}

SCAM_TYPES = [
    {
        "name": "Falsa Central do Banco",
        "channel": "whatsapp",
        "tip": "O banco nunca pede senha, código de SMS ou Pix por telefone ou WhatsApp.",
    },
    {
        "name": "Falso Pix / Transferência Indevida",
        "channel": "whatsapp",
        "tip": "Confirme o destinatário no app do banco antes de qualquer transferência.",
    },
    {
        "name": "Golpe do Parente / Número Novo",
        "channel": "whatsapp",
        "tip": "Ligue para o número antigo da pessoa e confirme a história antes de enviar dinheiro.",
    },
    {
        "name": "Entrega Falsa / Taxa Alfandegária",
        "channel": "sms",
        "tip": "Rastreie encomendas apenas no site oficial dos Correios ou da loja.",
    },
    {
        "name": "Phishing de Conta",
        "channel": "email",
        "tip": "Nunca clique em links de login recebidos por e-mail; acesse o site digitando o endereço.",
    },
    {
        "name": "Prêmio / Recompensa Falsa",
        "channel": "sms",
        "tip": "Desconfie de prêmios que você não disputou e de pedidos de dados para resgatar.",
    },
    {
        "name": "Golpe de Órgão Público / Multa Falsa",
        "channel": "sms",
        "tip": "Consulte multas e pendências somente nos portais oficiais do governo.",
    },
    {
        "name": "Empréstimo Fácil / Venda Falsa",
        "channel": "social",
        "tip": "Desconfie de empréstimos sem consulta que exigem taxa antecipada via Pix.",
    },
]


def _normalize_channel(value: object) -> str:
    if isinstance(value, str):
        channel = value.strip().lower()
        if channel in VALID_CHANNELS:
            return channel
    return "whatsapp"


@app.get("/health")
async def health() -> dict:
    return {
        "status": "ok",
        "llm_configured": settings.use_llm,
        "model": settings.llm_model if settings.use_llm else None,
        "version": "2.0.0",
    }


@app.get("/scam-types")
async def scam_types() -> list[dict]:
    return SCAM_TYPES


@app.post("/analyze", response_model=AnalyzeResponse)
async def analyze(request: Request) -> AnalyzeResponse:
    content_type = request.headers.get("content-type", "")

    text = ""
    image_bytes: bytes | None = None
    image_mime: str | None = None
    channel = "whatsapp"

    if content_type.startswith("application/json"):
        body = await request.json()
        text = (body.get("text") or "").strip()
        channel = _normalize_channel(body.get("channel"))
    else:
        form = await request.form()
        text = str(form.get("text") or "").strip()
        channel = _normalize_channel(form.get("channel"))
        image = form.get("image")
        if hasattr(image, "read") and getattr(image, "filename", None):
            if image.content_type not in ALLOWED_IMAGE_TYPES:
                raise HTTPException(
                    status_code=400,
                    detail="Formato de imagem inválido. Use PNG, JPEG ou WebP.",
                )
            image_bytes = await image.read()
            if len(image_bytes) > settings.max_image_mb * 1024 * 1024:
                raise HTTPException(
                    status_code=413,
                    detail=f"Imagem excede o limite de {settings.max_image_mb} MB.",
                )
            image_mime = image.content_type

    if not text and not image_bytes:
        raise HTTPException(
            status_code=400,
            detail="Envie um texto suspeito e/ou uma imagem para análise.",
        )

    heuristics = run_heuristics(text, channel=channel)
    url_analyses = await inspect_urls(
        heuristics.extracted_urls,
        expand_shorteners=True,
    )

    result = await analyze_with_llm(
        text=text,
        heuristics=heuristics,
        image_bytes=image_bytes,
        image_mime=image_mime,
        channel=channel,
        url_analyses=url_analyses,
    )

    if not result.url_analyses:
        result.url_analyses = url_analyses
    result.channel = channel

    return result
