from fastapi import FastAPI, HTTPException, Request
from fastapi.middleware.cors import CORSMiddleware

from app.config import settings
from app.heuristics import run_heuristics
from app.llm import analyze_with_llm
from app.schemas import AnalyzeResponse

app = FastAPI(title="Scam Detector API", version="0.1.0")

app.add_middleware(
    CORSMiddleware,
    allow_origins=settings.cors_origins_list,
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

ALLOWED_IMAGE_TYPES = {"image/png", "image/jpeg", "image/webp"}


@app.get("/health")
async def health() -> dict:
    return {"status": "ok", "mode": "llm" if settings.use_llm else "fallback"}


@app.post("/analyze", response_model=AnalyzeResponse)
async def analyze(request: Request) -> AnalyzeResponse:
    content_type = request.headers.get("content-type", "")

    text = ""
    image_bytes: bytes | None = None
    image_mime: str | None = None

    if content_type.startswith("application/json"):
        body = await request.json()
        text = (body.get("text") or "").strip()
    else:
        form = await request.form()
        text = str(form.get("text") or "").strip()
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

    heuristics = run_heuristics(text)
    return await analyze_with_llm(
        text=text,
        heuristics=heuristics,
        image_bytes=image_bytes,
        image_mime=image_mime,
    )
