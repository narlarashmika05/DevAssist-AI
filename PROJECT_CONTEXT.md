# PROJECT_CONTEXT: AI-Powered Developer Assistant

Living status file. Last updated 2026-11-24: ALL 15 MODULES COMPLETE, live Gemini verified.

## Stack (decided)
- Backend: Python 3.11.9 (venv `backend/venv`), FastAPI, Pydantic v2, SQLAlchemy 2, Alembic, PyMySQL
- DB: MySQL 9.7 (service `MySQL97`), databases `devassist` + `devassist_test`, user `devassist_user`; migrations 0001-0005 at head
- AI: Gemini via `google-genai` (generation only); local `all-MiniLM-L6-v2` embeddings + `ms-marco-MiniLM-L-6-v2` reranker
- RAG: LangChain (`langchain-core`, `langchain-text-splitters`, `langchain-community` FAISS wrapper) + `faiss-cpu`; `pypdf`
- Frontend: React 19, Vite 8, Tailwind 4, Axios, React Router 8, react-markdown + remark-gfm + rehype-highlight, lucide-react; Vitest
- Auth: JWT (PyJWT HS256, 60 min) + Argon2id; `revoked_tokens` for logout; failed-login rate limit
- Git: the user runs all git commands (repo not yet initialised in this folder)

## Module status
| # | Module | Status | Evidence |
|---|---|---|---|
| 1 | Project setup | ✅ | health/CORS/error tests; Vite proxy → FastAPI → MySQL verified |
| 2 | Secure authentication | ✅ | `test_auth.py`, `test_users.py` (incl. rate limit, forged tokens, account deletion) |
| 3 | AI technical Q&A (Gemini) | ✅ | `test_llm.py`, `test_classifier.py`, `test_chat.py`; **live verified 2026-11-24** (grounded answers with [S1] citations, code explain) |
| 4 | Complete RAG pipeline | ✅ | `test_rag.py`; KB indexed live (124 chunks); `docs/rag-pipeline.md` explains all 10 steps |
| 5 | Semantic search & retrieval | ✅ | threshold, filters, boost, dedupe, rerank; 11/11 subject retrieval test |
| 6 | FastAPI REST APIs | ✅ | Postman/Newman 38 requests, 53/53 assertions passed |
| 7 | React frontend | ✅ | 13 Vitest tests; `npm run build` OK (code-split). Not yet clicked through in a real browser |
| 8 | Conversation history | ✅ | `test_conversations.py` (isolation on every endpoint) |
| 9 | Code explanation | ✅ (live verified) | `test_code_tools.py` |
| 10 | Code debugger | ✅ (mocked LLM) | `test_code_tools.py` |
| 11 | Code generation | ✅ (mocked LLM) | `test_code_tools.py` |
| 12 | Documentation knowledge base | ✅ | `test_documents.py`; live smoke test upload → page-referenced search |
| 13 | Advanced chat features | ✅ | search, rename, pin, folders, citations |
| 14 | Analytics dashboard | ✅ | `test_analytics.py`; chart colour validated with the dataviz validator |
| 15 | Testing & deployment | ✅ except Docker build | Pytest 121 ✓, Vitest 13 ✓, Newman 53 ✓, smoke 18 ✓. Docker files written, **not built (Docker not installed)**. CI workflow written, not run |

## Key files
- Backend app: `backend/app/{main.py, core/, db/, models/, schemas/, services/, api/v1/, ai/, rag/}`
- Migrations: `backend/alembic/versions/0001…0005`
- Knowledge base: `backend/knowledge_base/*.md` (11 subjects); rebuild: `python -m app.rag.build_kb`
- Tests: `backend/tests/` (conftest uses `devassist_test`, temp DATA_DIR, FakeLLM), `frontend/src/test/`
- Scripts: `backend/scripts/init_db.sql`, `backend/scripts/smoke_test.py`
- API testing: `postman/DevAssist.postman_collection.json` + `postman/sample-docs/`
- Deployment: `backend/Dockerfile`, `frontend/Dockerfile`, `frontend/nginx.conf`, `docker-compose.yml`, `.env.docker.example`, `.github/workflows/ci.yml`
- Docs: `README.md`, `docs/{architecture, rag-pipeline, api, testing, deployment}.md`

## Run
- Backend: `cd backend; .\venv\Scripts\Activate.ps1; uvicorn app.main:app --reload` → http://localhost:8000/docs
- Frontend: `cd frontend; npm run dev` → http://localhost:5173
- Tests: `cd backend; pytest` · `cd frontend; npm test` · `npx newman run postman/DevAssist.postman_collection.json`

## Pending (optional, needs the user)
1. `git init -b main` in the project root, then commit (the user handles Git).
2. Install Docker Desktop and run `docker compose up --build` once to validate the containers.
3. Click through the UI in a browser (register → chat → upload → dashboard).

## Gemini status (2026-11-24)
- User's key is in `backend/.env` and is accepted by Google.
- `gemini-2.5-flash` is closed to new users (404) → default switched to `gemini-3.8-flash` (config, .env, examples, compose, docs).
- `gemini-3.8-flash` was overloaded (503) and then out of free quota (429), so `GEMINI_FALLBACK_MODELS` (default `gemini-3.5-flash-lite`) was added:
  on overload/quota/timeout/missing model the client switches model (no fallback on bad-key errors; no retries on 429 when a backup exists).
- Live result: KB question answered by gemini-3.5-flash-lite in ~2.5 s, citing [S1] os.md > Deadlock; document question answered "port 7311 [S1]".

- 2026-11-27 fix for "Request timed out" in the UI: the google-genai SDK silently retried internally (~90 s per
  "attempt"), so 3 app retries exceeded the frontend's 120 s timeout before fallback. Now: SDK retries disabled
  (`HttpRetryOptions(attempts=1)`), 100 s total budget per request, one attempt per model when a backup exists,
  5-min cooldown for failing models. Live: Java explain 10.1 s (1st), 3.1 s (2nd) via gemini-3.5-flash-lite.

## Known follow-ups
- `langchain-community` is being sunset upstream: pinned `<0.5`; only `rag/vector_store.py` depends on it.
- Login rate limiter is in-memory (single process). Use Redis if running multiple workers.
- No streaming responses yet (answers arrive whole).
