"""End-to-end smoke test against a RUNNING server (real MySQL, real FAISS).

    cd backend
    python scripts/smoke_test.py                       # via Vite proxy (default)
    python scripts/smoke_test.py http://localhost:8000 # backend directly

Creates a temporary user, exercises every module, then deletes the user.
Chat/code endpoints are expected to return 503 when GEMINI_API_KEY is unset.
"""
import sys
import time
import uuid
from pathlib import Path

import httpx

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
from tests.utils import make_pdf  # noqa: E402

BASE = (sys.argv[1] if len(sys.argv) > 1 else "http://localhost:5173").rstrip("/") + "/api/v1"
ok = True


def check(name, cond, extra=""):
    global ok
    ok &= bool(cond)
    print(f"  [{'PASS' if cond else 'FAIL'}] {name} {extra}")


def main() -> int:
    c = httpx.Client(base_url=BASE, timeout=120)

    print("Health")
    for _ in range(60):
        h = c.get("/health").json()
        if h["knowledge_base_chunks"] > 0:
            break
        time.sleep(2)
    check("database ok", h["database"] == "ok")
    check("knowledge base indexed", h["knowledge_base_chunks"] > 0, f"({h['knowledge_base_chunks']} chunks)")
    ai = h["ai_configured"]
    print(f"  AI configured: {ai} (model {h['llm_model']})")

    print("Auth")
    name = f"smoke_{uuid.uuid4().hex[:8]}"
    r = c.post("/auth/register", json={"username": name, "email": f"{name}@example.com",
                                       "password": "Smoke12345"})
    check("register 201", r.status_code == 201)
    tok = c.post("/auth/login", json={"username": name, "password": "Smoke12345"}).json()["access_token"]
    c.headers["Authorization"] = f"Bearer {tok}"
    check("GET /users/me", c.get("/users/me").json()["username"] == name)

    try:
        print("Documents + semantic search")
        pdf = make_pdf(["Orion Cache manual page one.",
                        "The eviction policy of Orion Cache is LFU with decay 0.8.",
                        "Orion Cache listens on port 7311."])
        r = c.post("/documents", files={"file": ("orion.pdf", pdf, "application/pdf")})
        check("upload PDF 201", r.status_code == 201, r.text[:120] if r.status_code != 201 else "")
        doc = r.json()
        check("3 pages indexed", doc.get("page_count") == 3)
        r = c.post("/search", json={"query": "which eviction policy?", "scope": "documents"}).json()
        check("search finds page 2", r["results"] and r["results"][0]["page"] == 2)
        r = c.post("/search", json={"query": "four conditions for deadlock", "scope": "kb"}).json()
        check("KB search -> os.md", r["results"] and r["results"][0]["source"] == "os.md")

        print("Chat / code tools")
        r = c.post("/chat", json={"message": "What port does Orion Cache use?",
                                  "document_ids": [doc["id"]]})
        if ai:
            check("chat 200 with sources", r.status_code == 200 and
                  r.json()["assistant_message"]["sources"], r.text[:200])
            if r.status_code == 200:
                print("  Answer preview:", r.json()["assistant_message"]["content"][:200].replace("\n", " "))
            r2 = c.post("/code/explain", json={"code": "def f(n):\n    return n * 2"})
            check("code explain 200", r2.status_code == 200, r2.text[:200])
        else:
            check("chat 503 without key", r.status_code == 503 and r.json()["code"] == "AI_NOT_CONFIGURED")

        print("Conversations / folders / analytics")
        conv = c.post("/conversations", json={"title": "Smoke test"}).json()
        check("create conversation", conv["title"] == "Smoke test")
        check("rename", c.patch(f"/conversations/{conv['id']}", json={"title": "Renamed"}).json()["title"] == "Renamed")
        f = c.post("/folders", json={"name": "Smoke"}).json()
        check("move to folder", c.patch(f"/conversations/{conv['id']}",
                                        json={"folder_id": f["id"]}).json()["folder_id"] == f["id"])
        check("search conversations", c.get("/conversations", params={"q": "Renamed"}).json()["total"] == 1)
        s = c.get("/analytics/summary").json()
        check("analytics", s["total_documents"] == 1 and len(s["daily_activity"]) == 14)
        check("delete document", c.delete(f"/documents/{doc['id']}").status_code == 204)
        check("delete conversation", c.delete(f"/conversations/{conv['id']}").status_code == 204)
        check("logout", c.post("/auth/logout").status_code == 204)
        check("token revoked", c.get("/users/me").status_code == 401)
    finally:
        from sqlalchemy import delete

        from app.db.session import SessionLocal
        from app.models import User
        with SessionLocal() as db:
            db.execute(delete(User).where(User.username == name))
            db.commit()
        print(f"Cleanup: removed {name}")

    print("\nRESULT:", "ALL PASSED" if ok else "FAILURES")
    return 0 if ok else 1


if __name__ == "__main__":
    sys.exit(main())
