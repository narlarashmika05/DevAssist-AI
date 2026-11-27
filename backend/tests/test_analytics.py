"""Module 14: per-user analytics."""
from datetime import date


def test_empty_dashboard(client, make_user):
    _, h = make_user()
    r = client.get("/api/v1/analytics/summary", headers=h)
    assert r.status_code == 200
    s = r.json()
    assert s["total_questions"] == 0 and s["total_conversations"] == 0
    assert len(s["daily_activity"]) == 14
    assert s["daily_activity"][-1]["day"] == date.today().isoformat()
    assert s["avg_response_ms"] is None


def test_dashboard_counts_and_groups(client, make_user, kb_index):
    _, h = make_user()
    _, other = make_user("bob")
    c = client.post("/api/v1/chat", headers=h,
                    json={"message": "Explain list comprehension in Python"}).json()
    client.post("/api/v1/chat", headers=h,
                json={"message": "What about Python generators?",
                      "conversation_id": c["conversation_id"]})
    client.post("/api/v1/chat", headers=h, json={"message": "What is the TCP handshake?"})
    client.post("/api/v1/code/explain", headers=h,
                json={"code": "def f(x):\n    return x * 2"})
    client.post("/api/v1/chat", headers=other, json={"message": "Java streams?"})

    s = client.get("/api/v1/analytics/summary", headers=h).json()
    assert s["total_questions"] == 4
    assert s["total_conversations"] == 3
    assert s["questions_last_7_days"] == 4
    assert s["avg_response_ms"] == 12
    assert s["rag_answers_with_sources"] >= 2
    assert s["top_languages"][0] == {"label": "python", "count": 3}
    assert {"label": "networks", "count": 1} in s["top_topics"]
    assert {"label": "explain", "count": 1} in s["modes"]
    assert s["daily_activity"][-1]["count"] == 4
    assert s["recent_activity"][0]["mode"] == "explain"
    assert len(s["recent_activity"]) == 4                     # bob's question excluded


def test_analytics_requires_auth(client):
    assert client.get("/api/v1/analytics/summary").status_code == 401
