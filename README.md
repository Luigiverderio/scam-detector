# Scam Detector

Detector de golpes digitais para mensagens do dia a dia no Brasil. Cole o texto ou um print de WhatsApp, SMS, e-mail ou rede social e receba um veredito explicado: score de risco, trechos suspeitos, táticas de manipulação e o que fazer.

- **Site do projeto:** https://luigiverderio.github.io/scam-detector/
- **Vídeo de apresentação:** https://www.youtube.com/watch?v=bc3X9askVx0
- **Projeto do Hack Brasil 2026, trilha de Cibersegurança.**

## O problema

Golpes chegam pelo celular todos os dias: falsa central do banco, falso parente com número novo, entrega dos Correios com taxa, prêmio que nunca foi disputado, falso Detran, falso INSS, vaga de emprego que cobra taxa e por aí vai. A vítima precisa decidir em segundos se clica, responde ou paga — e normalmente não tem com quem contar na hora.

Ferramentas genéricas dizem apenas "suspeito" ou "seguro", sem explicar o porquê nem o que fazer depois. Quem cai no golpe também não sabe como pedir devolução do Pix ou registrar boletim de ocorrência.

## A solução

O Scam Detector cruza três camadas e devolve uma resposta acionável:

1. **Heurísticas brasileiras** — padrões de golpes comuns no Brasil (falsa central, parente/número novo, entrega falsa, prêmio, Detran/CNH, empréstimo, número errado), extração de URLs, telefones e valores em reais.
2. **IA multimodal** — lê o texto e também prints de tela, com saída estruturada em JSON (tipo de golpe, resumo, sinais de alerta, trechos grifados, táticas de manipulação e ação segura).
3. **Inspeção de links** — verifica typosquatting de marcas brasileiras, punycode, IP literal, falta de HTTPS e expande encurtadores com proteção contra SSRF.

O resultado traz:

- **Score de 0 a 100** com veredito `seguro` (abaixo de 30), `suspeito` (30 a 69) ou `provavel_golpe` (70 ou mais);
- **Trechos suspeitos grifados** na própria mensagem;
- **Táticas de manipulação** identificadas (urgência artificial, autoridade falsa, ganância, vínculo emocional, isca de engajamento);
- **Checklist do que fazer** e um **aviso pronto para copiar** e mandar para a família;
- **Modo emergência** para quem já caiu no golpe: MED do Pix, Boletim de Ocorrência online, troca de senhas e 2FA;
- **Histórico local** das últimas análises, guardado apenas no navegador.

Se a IA não estiver configurada ou falhar, o backend responde com as regras locais (modo heurístico) — o app continua funcionando.

## Para quem é

- **Pessoas comuns** que recebem SMS e WhatsApp de banco, entrega, prêmio ou parente e precisam decidir em segundos se é golpe.
- **Famílias e idosos** que querem proteger parentes no celular, com um aviso pronto para copiar e enviar no WhatsApp.
- **Pequenos negócios e autônomos** que recebem cobranças, propostas e links de clientes sem uma equipe de segurança.

O produto não substitui perícia ou orientação jurídica: ele dá uma leitura rápida, explicada e acionável para a decisão do dia a dia.

## Demonstração

Abra o site e clique em um dos exemplos. Alguns casos usados nos testes:

| Mensagem | Resultado esperado |
| --- | --- |
| "Parabéns, você acaba de ganhar 10.000 reais em prêmios, responda confirma para receber suas recompensas." | `provavel_golpe`, ~85 |
| "Sua conta será bloqueada em 30 minutos. Acesse o link e informe o código que enviamos por SMS." | `provavel_golpe`, ~90 |
| "Detran: sua CNH está suspensa. Regularize agora em detran-consulta-br.xyz" | `provavel_golpe`, ~85 |
| "Oi, desculpa, acho que peguei o número errado. Mas já que respondeu, podemos conversar?" | `suspeito`, ~45 (abertura do golpe do número errado) |
| "Oi, tudo bem? Confirmando a consulta da dentista amanhã às 9h. Leve o cartão do convênio." | `seguro`, ~0 |

O score pode variar alguns pontos conforme o modelo de IA configurado; o veredito segue as faixas acima.

## Stack

- **Backend:** Python 3.11+, FastAPI, Pydantic, httpx, pytest
- **Frontend:** React 19, TypeScript, Vite, Tailwind CSS 4, lucide-react
- **IA:** qualquer endpoint compatível com a API OpenAI (OpenAI, NVIDIA NIM, Gemini via endpoint compatível etc.)

## Estrutura do projeto

```text
scam-detector/
├── README.md
├── backend/
│   ├── app/
│   │   ├── main.py           # App FastAPI, CORS e rotas (/health, /analyze)
│   │   ├── schemas.py        # Modelos Pydantic de entrada e saída
│   │   ├── heuristics.py     # Padrões de golpes BR, URLs, telefones e valores
│   │   ├── url_inspector.py  # Typosquatting, punycode, IP, HTTP e encurtadores
│   │   ├── llm.py            # Prompt, chamada ao LLM e fallback heurístico
│   │   └── config.py         # Variáveis de ambiente
│   ├── tests/                # Testes do backend (pytest)
│   ├── requirements.txt
│   └── .env.example
├── frontend/
│   ├── src/
│   │   ├── App.tsx
│   │   ├── components/       # Formulário, resultado, histórico, checklist, links
│   │   ├── data/examples.ts  # Mensagens de exemplo
│   │   ├── services/api.ts   # Cliente HTTP para POST /analyze
│   │   └── services/history.ts # Histórico no localStorage
│   ├── package.json
│   └── .env.example
└── docs/
    └── index.html            # Página pública (GitHub Pages)
```

## Como rodar localmente

Pré-requisitos: Python 3.11+, Node.js 18+ e npm.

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

O backend sobe em `http://127.0.0.1:8000`. A documentação interativa fica em `http://127.0.0.1:8000/docs`.

Sem chave de IA, o app já funciona no modo heurístico (`MOCK_LLM=false` com `LLM_API_KEY` vazio cai no fallback). Para usar a IA, preencha no `backend/.env`:

```env
LLM_API_KEY=sua-chave
LLM_BASE_URL=https://integrate.api.nvidia.com/v1   # ou outro endpoint compatível com OpenAI
LLM_MODEL=modelo-escolhido
```

### Frontend

```bash
cd frontend
npm install
cp .env.example .env
npm run dev
```

Abra `http://localhost:5173`. O `frontend/.env` aponta para `VITE_API_URL=http://127.0.0.1:8000`.

### Testes

```bash
cd backend
pytest
```

### Build de produção

```bash
cd frontend
npm run build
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

`GET /health` responde `{"status": "ok"}` para monitoramento.

## Privacidade e limitações

- O texto e o print são enviados ao backend apenas para a análise; a chave da IA fica no servidor e nunca vai para o navegador.
- O histórico fica no `localStorage` do próprio navegador e pode ser apagado pelo usuário.
- A análise é uma orientação, não um laudo. Em caso de dúvida, procure o canal oficial da instituição.
- O modo heurístico cobre os padrões mais comuns, mas golpes novos podem passar; por isso a IA é usada em conjunto.
