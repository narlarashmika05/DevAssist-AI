# Deployment

## Option A: Docker Compose (recommended)

```bash
cp .env.docker.example .env        # MYSQL_ROOT_PASSWORD, DB_PASSWORD, JWT_SECRET_KEY, GEMINI_API_KEY
docker compose up --build -d
docker compose logs -f backend     # wait for "RAG warm-up complete"
# open http://localhost:8080
```

| Service | Image | Notes |
|---|---|---|
| `mysql` | mysql:8.4 | Volume `mysql_data`; healthcheck gates the backend |
| `backend` | `backend/Dockerfile` | Python 3.11-slim, CPU-only torch, models baked in at build time, non-root user, runs `alembic upgrade head` on start, volume `backend_data` for uploads/FAISS/logs |
| `frontend` | `frontend/Dockerfile` | Multi-stage: Node build → nginx; proxies `/api` to the backend (same origin, no CORS), SPA fallback, security headers, 25 MB upload limit |

> These Docker files were written but **not built on the development machine** (Docker was not
> installed). Run `docker compose up --build` once before relying on them.

## Option B: Manual (VM / bare metal)

1. MySQL 8+: run `backend/scripts/init_db.sql` (with a strong password).
2. Backend: `pip install -r requirements.txt`, create `.env` from `.env.example` with `ENVIRONMENT=production`, then
   `alembic upgrade head` and
   `uvicorn app.main:app --host 127.0.0.1 --port 8000 --workers 1 --proxy-headers`.
3. Frontend: `npm ci && npm run build`. Serve `dist/` with nginx using `frontend/nginx.conf`
   (change `proxy_pass` to `http://127.0.0.1:8000`).
4. Put TLS (e.g. Let's Encrypt) in front of nginx.

## Production checklist

- [ ] Strong unique `JWT_SECRET_KEY` (≥32 chars) and DB passwords. Never commit `.env`.
- [ ] `GEMINI_API_KEY` set. Restrict the key to the Generative Language API in Google AI Studio.
- [ ] `CORS_ORIGINS` set to the real frontend origin only.
- [ ] HTTPS everywhere. Tokens are bearer tokens in `localStorage`, so keep the CSP strict and never render raw HTML (react-markdown already doesn't).
- [ ] `LOG_FILE` set for rotating file logs (5 × 5 MB).
- [ ] Back up the MySQL volume **and** `backend/data/` (uploads + FAISS indexes).
- [ ] One uvicorn worker, or move the login rate limiter to Redis: it is in-memory, per process.

## Configuration reference

All settings live in `backend/.env` (see `.env.example`). The ones you'll touch most:

| Variable | Default | Purpose |
|---|---|---|
| `GEMINI_MODEL` | `gemini-3.8-flash` | Any Gemini model your key can access |
| `GEMINI_FALLBACK_MODELS` | `gemini-3.5-flash-lite` | Comma-separated backups used automatically when the main model is overloaded, rate-limited, slow or unavailable (not on key errors) |
| `GEMINI_TOTAL_TIMEOUT_SECONDS` | 100 | Time budget per AI request (must stay below the frontend's 120 s Axios timeout) |
| `GEMINI_MODEL_COOLDOWN_SECONDS` | 300 | How long an overloaded / rate-limited model is skipped before being tried first again |
| `RAG_MIN_SCORE` | 0.35 | Raise for stricter grounding, lower for more context |
| `RAG_TOP_K` | 4 | Chunks sent to the LLM |
| `RAG_RERANK` | true | Cross-encoder reranking |
| `CHUNK_SIZE` / `CHUNK_OVERLAP` | 900 / 150 | Rebuild the KB and re-upload documents after changing these |
| `CHAT_HISTORY_MESSAGES` | 10 | Conversation memory sent to the model |
| `MAX_UPLOAD_MB` | 20 | Upload limit (keep nginx `client_max_body_size` above it) |

## Known follow-ups

- `langchain-community` (which provides the FAISS wrapper) is being sunset upstream. It is pinned to
  `<0.5`. Migrate `rag/vector_store.py` to the official standalone FAISS integration when one is
  published; only that file depends on it.
- Answers are returned whole. Streaming (Server-Sent Events) would make long answers appear sooner.
