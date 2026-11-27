# Testing

| Suite | Command | Count | What it covers |
|---|---|---|---|
| Backend (Pytest) | `cd backend && pytest` | 121 | everything below |
| Frontend (Vitest) | `cd frontend && npm test` | 13 | Markdown/code blocks/copy, XSS safety, sources, chat input, validation helpers, route guard |
| API (Postman/Newman) | `npx newman run postman/DevAssist.postman_collection.json --env-var baseUrl=http://localhost:8000` | 38 requests / 53 assertions | full user journey against a running server; deletes its own test account |
| End-to-end smoke | `python backend/scripts/smoke_test.py [url]` | 18 checks | real MySQL + FAISS through the Vite proxy |

## Backend test files

| File | Module | Highlights |
|---|---|---|
| `test_health.py` | 1 | DB reachable, error format, CORS, request id |
| `test_auth.py` | 2 | Argon2 hash stored, duplicate/validation errors, login by username or email, same error for unknown user, forged/expired/`alg=none` tokens rejected, logout revocation, rate limiting |
| `test_users.py` | 2 | Profile update, email conflict, password change, account deletion (files + vectors) |
| `test_classifier.py` | 3 | Language detection for 9 snippets/questions, topic detection, `os` module ≠ operating systems |
| `test_llm.py` | 3 | Gemini wrapper with mocked SDK: role mapping, retries on 5xx, error-code mapping, timeouts, empty answers, model fallback (overload/quota/missing model, never on bad key) |
| `test_rag.py` | 4-5 | PDF page extraction, chunk overlap, normalised embeddings, FAISS add/search/delete/persist, path traversal, **retrieval quality on all 11 subjects**, off-topic → no context, strict subject filter, dedupe + rerank |
| `test_chat.py` | 3/5/8 | Context + citations reach the prompt, history sent on continuation, cross-user conversation → 404, LLM failure saves nothing, 503 without key (validation still first) |
| `test_conversations.py` | 6/8/13 | Ordering, counts, pagination, search (with `%` escaping), rename/pin, cascade delete, isolation on every endpoint, folders |
| `test_documents.py` | 4/12 | Upload PDF/MD/TXT, page references in search and chat, validation (415/413/422), privacy, delete cleans file + vectors |
| `test_code_tools.py` | 9-11 | Mode-specific prompt sections, language detection, conversation continuation |
| `test_analytics.py` | 14 | Totals, groupings, zero-filled 14-day series, per-user scoping |

## How tests are isolated

- `tests/conftest.py` sets `DB_NAME=devassist_test` **before** importing the app and refuses to run against a non-`_test` database.
- Tables are created once per session and emptied after every test.
- FAISS indexes and uploads go to a temporary directory.
- Gemini is replaced by `FakeLLM`, which records prompts so tests can assert what the model *would* receive. No API key or network is needed.
- The real local embedding and reranker models are used, so retrieval tests measure real quality.
