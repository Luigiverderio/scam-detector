# AGENTS.md

## Stack

- Backend: FastAPI + Pydantic v2 + httpx + pytest
- Frontend: React + Vite + TypeScript + Tailwind CSS

## Contrato congelado: `POST /analyze`

Retorna `AnalyzeResponse` com os campos exatos:

- `risk_score` (0..100)
- `verdict` (`"seguro" | "suspeito" | "provavel_golpe"`)
- `scam_type`
- `summary`
- `red_flags`
- `highlighted_phrases`
- `safe_action`
- `extracted_urls`
- `extracted_phones`
- `analysis_mode` (`"llm" | "heuristic_fallback"`)

## Regras

- Nunca alterar nomes de campos do contrato.
- Nunca alterar arquivos fora do escopo da tarefa atual.
