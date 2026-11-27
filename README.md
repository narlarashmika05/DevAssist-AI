# DevAssist AI: AI-Powered Developer Assistant

A full-stack assistant that answers programming and computer-science questions with
**Google Gemini**, grounds its answers in documentation through a **RAG pipeline (LangChain + FAISS)**,
and keeps each user's conversations, documents and analytics private in **MySQL**.

**Stack:** Python 3.11 · FastAPI · Pydantic v2 · SQLAlchemy 2 · Alembic · MySQL · Gemini API ·
LangChain · FAISS · sentence-transformers · React 19 · Vite · Tailwind CSS 4 · Axios · React Router ·
JWT · Argon2 · Pytest · Vitest · Postman/Newman · Docker

---

## Features

| Area | What it does |
|---|---|
| **Technical Q&A** | Answers about Python, Java, C, C++, JavaScript, React, SQL, DSA, DBMS, OS and Computer Networks, with conversation memory |
| **RAG pipeline** | Load → extract → chunk → embed → FAISS → semantic search → filter/rerank → grounded Gemini answer with `[S1]` citations |
| **Built-in knowledge base** | 11 curated subject notes indexed automatically on first start |
| **Document knowledge base** | Upload PDF / Markdown / text. Ask questions about them and see the source file and page for each passage |
| **Semantic search** | Vector search with metadata filters (subject, scope, document), a similarity threshold, de-duplication and cross-encoder reranking |
| **Code tools** | Explain code line by line (with complexity), debug (root cause → corrected code), generate code (sample I/O, edge cases, complexity) |
| **Conversations** | Saved in MySQL; continue, search, rename, pin, organise in folders, delete |
| **Analytics dashboard** | Total questions and conversations, top languages and topics, 14-day activity, recent activity |
| **Security** | Argon2id password hashing, JWT with real logout (token revocation), login rate limiting, per-user data isolation (404, never leak), per-user FAISS indexes, upload validation |

## Architecture

```
React (Vite, Tailwind) ──/api/v1──▶ FastAPI
                                      ├─ api/       routers + JWT dependency (get_current_user)
                                      ├─ services/  chat, conversations, documents, analytics, auth
                                      ├─ ai/        Gemini client · prompts · language/topic classifier
                                      └─ rag/       loader → splitter → embeddings → FAISS → retriever
                         MySQL ◀──────┘     FAISS indexes on disk: kb/ (shared) + user_<id>/ (private)
```

More detail: [docs/architecture.md](docs/architecture.md) · [docs/rag-pipeline.md](docs/rag-pipeline.md) ·
[docs/api.md](docs/api.md) · [docs/testing.md](docs/testing.md) · [docs/deployment.md](docs/deployment.md)

## Quick start (local)

Prerequisites: Python 3.11, Node 20+, MySQL 8+, and a free [Gemini API key](https://aistudio.google.com/apikey).

```bash
# 1. Database (as MySQL root). Edit the password inside the script first.
mysql -u root -p < backend/scripts/init_db.sql

# 2. Backend
cd backend
python -m venv venv
venv\Scripts\activate            # Windows  (macOS/Linux: source venv/bin/activate)
pip install -r requirements.txt
cp .env.example .env             # set DB_PASSWORD, JWT_SECRET_KEY, GEMINI_API_KEY
alembic upgrade head
uvicorn app.main:app --reload    # http://localhost:8000/docs

# 3. Frontend (second terminal)
cd frontend
npm install
cp .env.example .env
npm run dev                      # http://localhost:5173
```

On first start the backend downloads the embedding model (~90 MB) and indexes the knowledge base
in the background. `GET /api/v1/health` shows `knowledge_base_chunks` once it is ready.
Without `GEMINI_API_KEY` everything except AI answers works, and AI endpoints return `503 AI_NOT_CONFIGURED`.

## Docker

```bash
cp .env.docker.example .env      # fill in the secrets
docker compose up --build        # http://localhost:8080
```

## Tests

```bash
cd backend && pytest                     # 121 tests: auth, RAG quality, chat, isolation, documents, code tools, analytics
cd frontend && npm test                  # 13 component tests (Vitest + Testing Library)
npx newman run postman/DevAssist.postman_collection.json --env-var baseUrl=http://localhost:8000
python backend/scripts/smoke_test.py     # end-to-end against a running server
```

## Project structure

```
backend/
  app/
    api/v1/        auth, users, chat, code, conversations (+folders), documents (+search), analytics, health
    services/      business logic, always scoped by user_id
    ai/            llm.py (Gemini), prompts.py, classifier.py
    rag/           loader, splitter, embeddings, vector_store, retriever, pipeline, build_kb (CLI)
    models/        User, RevokedToken, Conversation, Message, Folder, Document
    schemas/       Pydantic request/response models
    core/          config, security (Argon2/JWT), exceptions, logging, rate_limit
  alembic/         migrations 0001-0005
  knowledge_base/  curated notes: python, java, c, cpp, javascript, react, sql, dsa, dbms, os, networks
  tests/
frontend/src/
  pages/           Login, Register, Chat, CodeTools, Documents, Dashboard, Profile, Status
  components/      chat (Markdown, CodeBlock, SourceList, Sidebar…), dashboard, layout, common
  context/         AuthContext (JWT session)
  api/             Axios client + endpoint wrappers
postman/           Postman collection (38 requests, 53 assertions) + sample docs
docs/              architecture, RAG pipeline, API, testing, deployment
```

## Design decisions

- **LangChain over LlamaIndex:** only the needed parts are used (`Document`, text splitters, FAISS wrapper).
  Each of the 10 RAG steps stays visible in its own module instead of being hidden behind a query engine.
- **Local embeddings + Gemini generation:** `all-MiniLM-L6-v2` is free, offline and fast on a CPU, with no
  rate limits. Gemini is used only where an LLM is needed.
- **Per-user FAISS indexes:** a search physically cannot return another user's chunks.
- **Rule-based language/topic classifier:** deterministic and free (no extra LLM call per message). It powers
  metadata filtering and the analytics dashboard.
- **Nothing is saved when the LLM fails:** a failed generation never leaves half a conversation behind.
