# Scam Detector — Hack Brasil

Detector de golpes digitais focado em mensagens e prints comuns no Brasil (WhatsApp, SMS, e-mail e links suspeitos), usando **Python (FastAPI)**, **LLM multimodal com saída estruturada** e **React**.

## Funcionalidades do MVP

- **Análise de texto ou print (imagem):** cole uma mensagem suspeita ou envie/cole um print (`Ctrl+V`).
- **Pré-checagem rápida:** extração de URLs, telefones e sinais heurísticos (encurtadores, urgência artificial, pedido de Pix/código).
- **Classificação via LLM:** retorno em JSON estruturado com:
  - `risk_score` (0 a 100)
  - `verdict` (`seguro`, `suspeito`, `provavel_golpe`)
  - `scam_type` (ex.: Falso Pix, Falsa Central do Banco, Golpe do Parente/Número Novo, Entrega Falsa)
  - `red_flags` (lista de sinais de alerta identificados)
  - `highlighted_phrases` (trechos suspeitos)
  - `safe_action` (orientação prática imediata)
- **Exemplos prontos para demo:** botões com cenários reais (golpes típicos e mensagem legítima) para demonstração rápida.

## Stack

- **Backend:** Python 3.11+, FastAPI, Pydantic, SDK do LLM escolhido
- **Frontend:** React, Vite, Tailwind CSS

## Estrutura do Projeto

```text
scam-detector/
├── README.md
├── backend/
│   ├── app/
│   │   ├── main.py          # App FastAPI, CORS e rotas (/health, /analyze)
│   │   ├── schemas.py       # Modelos Pydantic de entrada e saída estruturada
│   │   ├── heuristics.py    # Extração de URLs/telefones e sinais rápidos
│   │   ├── llm.py           # Prompt focado em golpes BR e chamada ao LLM
│   │   └── config.py        # Leitura de variáveis de ambiente
│   ├── requirements.txt
│   └── .env.example
└── frontend/
    ├── src/
    │   ├── App.tsx          # Tela principal (input texto/imagem + resultado)
    │   ├── components/
    │   │   ├── AnalyzerForm.tsx
    │   │   ├── ExampleChips.tsx
    │   │   └── ResultCard.tsx
    │   ├── data/
    │   │   └── examples.ts  # Mensagens de exemplo para demo
    │   └── services/
    │       └── api.ts       # Cliente HTTP para POST /analyze
    ├── package.json
    └── .env.example
```

## Contrato da API

### `POST /analyze`

Recebe texto e/ou imagem em `multipart/form-data` (ou JSON) e retorna:

```json
{
  "risk_score": 92,
  "verdict": "provavel_golpe",
  "scam_type": "Falsa Central do Banco",
  "summary": "A mensagem usa urgência para induzir clique em um domínio não oficial.",
  "red_flags": [
    "Domínio do link não pertence à instituição citada",
    "Tom de urgência ameaçando bloqueio imediato",
    "Solicitação de dados sensíveis fora do aplicativo oficial"
  ],
  "highlighted_phrases": [
    "sua conta será bloqueada em 30 minutos",
    "acesse agora para regularizar"
  ],
  "safe_action": "Não clique no link nem informe códigos. Abra o app oficial do banco para verificar."
}
```

## Como rodar localmente

### Backend

```bash
cd backend
python -m venv .venv
# Windows (PowerShell)
.\.venv\Scripts\Activate.ps1
pip install -r requirements.txt
cp .env.example .env
uvicorn app.main:app --reload
```

### Frontend

```bash
cd frontend
npm install
cp .env.example .env
npm run dev
```
