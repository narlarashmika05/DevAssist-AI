"""Modules 3, 5, 8: chat endpoint, RAG context + citations, conversation memory."""
from app.ai.llm import get_llm
from app.core.exceptions import AppError
from app.main import app

CHAT = "/api/v1/chat"


def test_chat_requires_auth(client):
    assert client.post(CHAT, json={"message": "hi"}).status_code == 401


def test_chat_creates_conversation_and_stores_both_messages(client, make_user, kb_index,
                                                            fake_llm):
    _, h = make_user()
    r = client.post(CHAT, headers=h,
                    json={"message": "What are the four conditions for deadlock?"})
    assert r.status_code == 200, r.text
    body = r.json()
    assert body["conversation_title"].startswith("What are the four conditions")
    assert body["detected_topic"] == "os"
    assert body["user_message"]["role"] == "user"
    bot = body["assistant_message"]
    assert bot["role"] == "assistant" and bot["model"] == "fake-llm"

    # RAG: context was sent to the LLM and sources are returned + flagged as cited
    assert "CONTEXT:" in fake_llm.last_turns[-1].content
    assert "Using context" in fake_llm.last_system
    assert bot["sources"][0]["label"] == "S1"
    assert bot["sources"][0]["source"] == "os.md"
    assert bot["sources"][0]["cited"] is True

    msgs = client.get(f"/api/v1/conversations/{body['conversation_id']}/messages",
                      headers=h).json()
    assert [m["role"] for m in msgs] == ["user", "assistant"]


def test_irrelevant_context_is_not_sent(client, make_user, kb_index, fake_llm):
    _, h = make_user()
    r = client.post(CHAT, headers=h, json={"message": "Write a haiku about autumn leaves"})
    assert r.status_code == 200
    assert "CONTEXT:" not in fake_llm.last_turns[-1].content
    assert r.json()["assistant_message"]["sources"] is None


def test_use_rag_false_skips_retrieval(client, make_user, kb_index, fake_llm):
    _, h = make_user()
    client.post(CHAT, headers=h, json={"message": "Explain the TCP handshake",
                                       "use_rag": False})
    assert "CONTEXT:" not in fake_llm.last_turns[-1].content


def test_continue_conversation_sends_history(client, make_user, fake_llm):
    _, h = make_user()
    first = client.post(CHAT, headers=h, json={"message": "What is a Python list?",
                                               "use_rag": False}).json()
    cid = first["conversation_id"]
    r = client.post(CHAT, headers=h, json={"message": "And a tuple?", "conversation_id": cid,
                                           "use_rag": False})
    assert r.status_code == 200 and r.json()["conversation_id"] == cid
    turns = fake_llm.last_turns
    assert [t.role for t in turns] == ["user", "assistant", "user"]
    assert turns[0].content == "What is a Python list?"
    assert turns[-1].content == "And a tuple?"


def test_cannot_post_into_someone_elses_conversation(client, make_user):
    _, alice = make_user("alice")
    _, bob = make_user("bob")
    cid = client.post(CHAT, headers=alice, json={"message": "hi there", "use_rag": False}
                      ).json()["conversation_id"]
    r = client.post(CHAT, headers=bob, json={"message": "sneaky", "conversation_id": cid})
    assert r.status_code == 404


def test_llm_failure_saves_nothing(client, make_user, fake_llm):
    _, h = make_user()
    fake_llm.error = AppError(429, "AI rate limit reached.", "AI_RATE_LIMITED")
    r = client.post(CHAT, headers=h, json={"message": "Explain recursion", "use_rag": False})
    assert r.status_code == 429 and r.json()["code"] == "AI_RATE_LIMITED"
    assert client.get("/api/v1/conversations", headers=h).json()["total"] == 0


def test_ai_not_configured_returns_503(client, make_user):
    _, h = make_user()
    app.dependency_overrides.pop(get_llm, None)       # use the real dependency, no key set
    r = client.post(CHAT, headers=h, json={"message": "hello"})
    assert r.status_code == 503 and r.json()["code"] == "AI_NOT_CONFIGURED"
    # validation still wins over "not configured"
    assert client.post(CHAT, headers=h, json={"message": "  "}).status_code == 422
    assert client.get("/api/v1/conversations", headers=h).json()["total"] == 0


def test_chat_validation(client, make_user):
    _, h = make_user()
    for body in ({"message": ""}, {"message": "   "}, {"message": "x" * 8001},
                 {"message": "hi", "subject": "cooking"}, {"message": "hi", "scope": "web"}):
        assert client.post(CHAT, headers=h, json=body).status_code == 422, body


def test_unknown_document_ids_rejected(client, make_user):
    _, h = make_user()
    r = client.post(CHAT, headers=h, json={"message": "summarise", "document_ids": [999]})
    assert r.status_code == 404
