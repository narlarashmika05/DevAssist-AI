"""Modules 4 + 12: document upload, indexing, search, grounded chat, isolation."""
from app.core.config import settings
from app.rag.vector_store import get_vector_store
from tests.utils import make_pdf

DOCS = "/api/v1/documents"

PAGES = [
    "Orion Cache Server manual. Chapter 1 explains installation on Linux servers.",
    "Chapter 2. The eviction policy of Orion Cache is LFU with a decay factor of 0.8. "
    "Entries that are accessed rarely are evicted first when memory is full.",
    "Chapter 3. Orion Cache listens on port 7311 and supports TLS client certificates.",
]


def _upload(client, h, name="orion.pdf", content=None, mime="application/pdf", subject=None):
    data = {"subject": subject} if subject else {}
    return client.post(DOCS, headers=h, data=data,
                       files={"file": (name, make_pdf(PAGES) if content is None else content,
                                       mime)})


def test_upload_pdf_indexes_pages(client, make_user):
    user, h = make_user()
    r = _upload(client, h)
    assert r.status_code == 201, r.text
    doc = r.json()
    assert doc["status"] == "ready" and doc["page_count"] == 3 and doc["chunk_count"] >= 3
    assert doc["original_name"] == "orion.pdf"
    assert get_vector_store().count(f"user_{user['id']}") == doc["chunk_count"]
    assert [d["id"] for d in client.get(DOCS, headers=h).json()] == [doc["id"]]


def test_search_returns_page_references(client, make_user):
    _, h = make_user()
    doc = _upload(client, h).json()
    r = client.post("/api/v1/search", headers=h,
                    json={"query": "Which eviction policy does Orion Cache use?",
                          "scope": "documents"})
    assert r.status_code == 200
    top = r.json()["results"][0]
    assert top["page"] == 2 and top["document_id"] == doc["id"]
    assert top["source"] == "orion.pdf" and "LFU" in top["text"]


def test_chat_grounded_in_selected_document(client, make_user, fake_llm):
    _, h = make_user()
    doc = _upload(client, h).json()
    r = client.post("/api/v1/chat", headers=h,
                    json={"message": "What port does Orion Cache listen on?",
                          "document_ids": [doc["id"]]})
    assert r.status_code == 200, r.text
    prompt = fake_llm.last_turns[-1].content
    assert "7311" in prompt and "orion.pdf, page 3" in prompt
    src = r.json()["assistant_message"]["sources"][0]
    assert src["page"] == 3 and src["scope"] == "document" and src["cited"] is True


def test_markdown_and_text_uploads(client, make_user):
    _, h = make_user()
    md = b"# Team Guide\n\n## Deploy\nRun make deploy after tests pass.\n"
    r = _upload(client, h, "guide.md", md, "text/markdown", subject="python")
    assert r.status_code == 201 and r.json()["subject"] == "python"
    r = _upload(client, h, "notes.txt", b"Plain text notes about B+ tree indexes.", "text/plain")
    assert r.status_code == 201 and r.json()["page_count"] == 1


def test_upload_validation(client, make_user, monkeypatch):
    _, h = make_user()
    assert _upload(client, h, "virus.exe", b"MZ...", "application/octet-stream").status_code == 415
    assert _upload(client, h, "fake.pdf", b"not really a pdf").status_code == 415
    assert _upload(client, h, "empty.txt", b"", "text/plain").status_code == 422
    assert _upload(client, h, "blank.txt", b"   \n\n  ", "text/plain").status_code == 422
    assert _upload(client, h, subject="cooking").status_code == 422
    monkeypatch.setattr(settings, "MAX_UPLOAD_MB", 0)
    assert _upload(client, h, "big.txt", b"x" * 10, "text/plain").status_code == 413
    assert client.get(DOCS, headers=h).json() == []          # nothing left behind


def test_documents_are_private(client, make_user, fake_llm):
    _, alice = make_user("alice")
    _, bob = make_user("bob")
    doc = _upload(client, alice).json()
    assert client.get(DOCS, headers=bob).json() == []
    assert client.get(f"{DOCS}/{doc['id']}", headers=bob).status_code == 404
    assert client.delete(f"{DOCS}/{doc['id']}", headers=bob).status_code == 404
    # bob's search never sees alice's chunks
    r = client.post("/api/v1/search", headers=bob,
                    json={"query": "Orion Cache eviction policy", "scope": "documents"})
    assert r.json()["count"] == 0
    assert client.post("/api/v1/chat", headers=bob,
                       json={"message": "x", "document_ids": [doc["id"]]}).status_code == 404


def test_delete_removes_file_vectors_and_record(client, make_user):
    user, h = make_user()
    doc = _upload(client, h).json()
    upload_dir = settings.DATA_DIR / "uploads" / f"user_{user['id']}"
    assert len(list(upload_dir.iterdir())) == 1
    assert client.delete(f"{DOCS}/{doc['id']}", headers=h).status_code == 204
    assert get_vector_store().count(f"user_{user['id']}") == 0
    assert list(upload_dir.iterdir()) == []
    assert client.get(f"{DOCS}/{doc['id']}", headers=h).status_code == 404


def test_search_validation(client, make_user):
    _, h = make_user()
    for body in ({"query": ""}, {"query": "x", "top_k": 0}, {"query": "x", "top_k": 50}):
        assert client.post("/api/v1/search", headers=h, json=body).status_code == 422
    assert client.post("/api/v1/search", json={"query": "x"}).status_code == 401
