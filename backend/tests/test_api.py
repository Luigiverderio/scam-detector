import base64

from fastapi.testclient import TestClient

from app.config import settings
from app.main import app
from app.schemas import AnalyzeResponse

client = TestClient(app)

PNG_1X1 = base64.b64decode(
    "iVBORw0KGgoAAAANSUhEUgAAAAEAAAABCAQAAAC1HAwCAAAAC0lEQVR42mNkYAAAAAYAAjCB0C8AAAAASUVORK5CYII="
)

GOLPE_BANCARIO = (
    "Aviso do Banco: sua conta será bloqueada. Regularize agora e "
    "confirme o código de 6 dígitos em https://banco-seguro.xyz/verificacao"
)

TEXTO_LEGITIMO = "Oi, confirmando nossa reunião amanhã às 14h no Insper."


def test_health_retorna_ok(monkeypatch):
    monkeypatch.setattr(settings, "mock_llm", True)

    response = client.get("/health")

    assert response.status_code == 200
    assert response.json()["status"] == "ok"


def test_analyze_json_golpe_bancario(monkeypatch):
    monkeypatch.setattr(settings, "mock_llm", True)

    response = client.post("/analyze", json={"text": GOLPE_BANCARIO})

    assert response.status_code == 200
    data = response.json()
    assert data["verdict"] == "provavel_golpe"
    assert data["risk_score"] >= 70


def test_analyze_multipart_texto_legitimo(monkeypatch):
    monkeypatch.setattr(settings, "mock_llm", True)

    response = client.post("/analyze", data={"text": TEXTO_LEGITIMO})

    assert response.status_code == 200
    assert response.json()["verdict"] == "seguro"


def test_analyze_multipart_apenas_imagem_png(monkeypatch):
    monkeypatch.setattr(settings, "mock_llm", True)

    response = client.post(
        "/analyze",
        files={"image": ("print.png", PNG_1X1, "image/png")},
    )

    assert response.status_code == 200
    AnalyzeResponse.model_validate(response.json())


def test_analyze_vazio_e_arquivo_invalido(monkeypatch):
    monkeypatch.setattr(settings, "mock_llm", True)

    vazio = client.post("/analyze")
    assert vazio.status_code == 400

    invalido = client.post(
        "/analyze",
        files={"image": ("notas.txt", b"conteudo qualquer", "text/plain")},
    )
    assert invalido.status_code == 400
