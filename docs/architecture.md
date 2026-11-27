# Architecture

## Layers

| Layer | Folder | Responsibility |
|---|---|---|
| HTTP | `app/api/v1/` | Routing, request/response models, status codes. No business logic. |
| Auth dependency | `app/api/deps.py` | `get_current_user`: decode the JWT, check revocation, load the user. Any route that declares it is protected. |
| Services | `app/services/` | Business rules. **Every query is filtered by `user_id`.** A resource owned by someone else returns 404. |
| AI | `app/ai/` | `llm.py` (provider interface + Gemini client with retries and error mapping), `prompts.py`, `classifier.py` |
| RAG | `app/rag/` | Ingestion and retrieval (see [rag-pipeline.md](rag-pipeline.md)) |
| Data | `app/models/`, `alembic/` | SQLAlchemy 2 models and versioned migrations |
| Core | `app/core/` | Settings from env, Argon2/JWT, uniform errors, logging, login rate limiter |

## Request flow: `POST /api/v1/chat`

1. **Auth:** the JWT is verified (signature, expiry, HS256 only, required claims) and its `jti` must not be revoked.
2. **Validation:** Pydantic rejects empty or oversized messages and unknown subjects or scopes (422).
3. **Ownership:** `conversation_id` and `document_ids` must belong to the caller (otherwise 404).
4. **Classify:** the rule-based classifier tags the question's programming language and topic.
5. **Retrieve:** the question is embedded, FAISS searches the shared `kb` index and the user's private index, then filters and reranking run.
6. **Prompt:** system rules for the mode (chat/explain/debug/generate), the last N messages, then a labelled CONTEXT block and the question.
7. **Generate:** Gemini is called (60 s timeout, retries on 429/5xx). Failures become 429, 502, 503 or 504 with clear messages.
8. **Persist:** the user and assistant messages (with sources, language, topic and latency) are saved in one transaction. If generation failed, nothing is saved.

## Database schema

```
users (id, username UQ, email UQ, password_hash, full_name, preferred_language, is_active, created_at, updated_at)
revoked_tokens (id, jti UQ, user_id FK→users CASCADE, expires_at, created_at)
folders (id, user_id FK CASCADE, name, created_at, UQ(user_id, name))
conversations (id, user_id FK CASCADE, title, folder_id FK→folders SET NULL, is_pinned,
               created_at DATETIME(6), updated_at DATETIME(6) = last activity)
messages (id, conversation_id FK CASCADE, user_id FK CASCADE, role, content LONGTEXT, mode,
          language, topic, sources JSON, model, latency_ms, created_at DATETIME(6))
documents (id, user_id FK CASCADE, original_name, stored_name (uuid), mime_type, size_bytes,
           subject, page_count, chunk_count, status, error, created_at, updated_at)
```

Indexes: `(user_id, updated_at)` on conversations, `(conversation_id, created_at)` and
`(user_id, created_at)` on messages. Timestamps use microsecond precision, so ordering by
activity stays correct when two events happen in the same second.

## Security controls

| Threat | Control |
|---|---|
| Password database leak | Argon2id hashes (salted, memory-hard); weak hashes upgraded on login |
| Username enumeration | Same error and same timing for an unknown user and a wrong password |
| Brute force | Failed-login limiter per (IP, username): 10/min → 429 + Retry-After |
| Token theft after logout | `jti` stored in `revoked_tokens` until expiry |
| JWT algorithm confusion | Only HS256 accepted; `sub`/`jti`/`exp`/`iat` required |
| Accessing other users' data | Every service query filtered by `user_id`; 404 (not 403); per-user FAISS index |
| Malicious uploads | Extension allow-list, PDF magic-byte check, streamed size limit, UUID file names |
| Path traversal | FAISS namespace regex `^(kb\|user_\d+)$`; uploads stored by UUID |
| XSS via model output | react-markdown never renders raw HTML |
| SQL injection | SQLAlchemy parameterised queries; LIKE wildcards escaped in search |
| Secrets in code | Everything comes from `.env` (git-ignored); the app refuses to start without a ≥32-character JWT secret |
