# API reference (`/api/v1`)

Interactive docs: **http://localhost:8000/docs** (Swagger; use *Authorize* to log in) and `/redoc`.
Postman: `postman/DevAssist.postman_collection.json`.

All errors share one format: `{"detail": "human readable", "code": "MACHINE_CODE"}`
(422 responses also include `errors: [...]` with field locations).

| Method | Path | Auth | Success | Notes |
|---|---|---|---|---|
| GET | `/health` | – | 200 | DB status, AI configured, KB chunk count |
| POST | `/auth/register` | – | 201 | username 3-50 `[A-Za-z0-9_]`, valid email, password ≥8 with a letter and a digit. 409 on duplicate |
| POST | `/auth/login` | – | 200 | JSON `{username (or email), password}` → `{access_token, token_type, expires_in, user}`. 401 / 429 |
| POST | `/auth/token` | – | 200 | Same, form-data (Swagger *Authorize*) |
| POST | `/auth/logout` | ✔ | 204 | Revokes the token |
| GET | `/users/me` | ✔ | 200 | Profile |
| PATCH | `/users/me` | ✔ | 200 | `full_name`, `email`, `preferred_language` (partial) |
| PUT | `/users/me/password` | ✔ | 204 | `{current_password, new_password}`. 400 when current is wrong |
| DELETE | `/users/me` | ✔ | 204 | Deletes the account, all data, files and indexes |
| POST | `/chat` | ✔ | 200 | `{message, conversation_id?, use_rag=true, scope=all\|kb\|documents, subject?, document_ids?}` |
| POST | `/code/explain` | ✔ | 200 | `{code, language?, conversation_id?}` |
| POST | `/code/debug` | ✔ | 200 | `{code, error_message?, expected_behavior?, language?, conversation_id?}` |
| POST | `/code/generate` | ✔ | 200 | `{requirement, language="python", notes?, conversation_id?}` |
| POST | `/conversations` | ✔ | 201 | `{title?, folder_id?}` |
| GET | `/conversations` | ✔ | 200 | `?q=&folder_id=&unfiled=&pinned=&limit=&offset=` → `{items, total}` (pinned first, then most recent) |
| GET | `/conversations/{id}` | ✔ | 200 | With `message_count`, `last_message_preview` |
| GET | `/conversations/{id}/messages` | ✔ | 200 | `?limit=&before_id=` (older pages) |
| PATCH | `/conversations/{id}` | ✔ | 200 | `{title?, is_pinned?, folder_id? (null = remove)}` |
| DELETE | `/conversations/{id}` | ✔ | 204 | Cascades to messages |
| GET/POST | `/folders` | ✔ | 200/201 | 409 on duplicate name |
| PATCH/DELETE | `/folders/{id}` | ✔ | 200/204 | Deleting keeps its conversations (unfiled) |
| POST | `/documents` | ✔ | 201 | multipart `file` (+ optional `subject`). 413 too large, 415 unsupported/fake PDF, 422 no text |
| GET | `/documents`, `/documents/{id}` | ✔ | 200 | |
| DELETE | `/documents/{id}` | ✔ | 204 | Removes file, vectors and record |
| POST | `/search` | ✔ | 200 | `{query, scope, subject?, document_ids?, top_k 1-20}`. Passages only, no LLM call |
| GET | `/analytics/summary` | ✔ | 200 | Totals, modes, top languages/topics, 14-day activity, recent activity |

### Chat response

```json
{
  "conversation_id": 12,
  "conversation_title": "What are the four conditions for a deadlock?",
  "detected_language": null,
  "detected_topic": "os",
  "user_message": { "id": 40, "role": "user", "content": "…", "mode": "chat", "...": "..." },
  "assistant_message": {
    "id": 41, "role": "assistant", "content": "Markdown answer citing [S1] …",
    "model": "gemini-3.8-flash", "latency_ms": 2140,
    "sources": [{ "label": "S1", "source": "os.md", "scope": "kb", "section": "Deadlock",
                  "page": null, "score": 0.71, "rerank_score": 6.2, "snippet": "…", "cited": true }]
  }
}
```

### AI error codes

| Status | code | Meaning |
|---|---|---|
| 503 | `AI_NOT_CONFIGURED` | `GEMINI_API_KEY` is empty |
| 502 | `AI_AUTH_ERROR` | Key rejected by Google |
| 502 | `AI_MODEL_NOT_FOUND` | `GEMINI_MODEL` doesn't exist for this key |
| 429 | `AI_RATE_LIMITED` | Free-tier quota hit (after retries) |
| 504 | `AI_TIMEOUT` | No response within `GEMINI_TIMEOUT_SECONDS` |
| 502 | `AI_EMPTY_RESPONSE` | Blocked or empty answer (finish reason included) |
