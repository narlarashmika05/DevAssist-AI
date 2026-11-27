"""Modules 9-11: code explanation, debugging and generation."""
PY_CODE = "def fib(n):\n    if n < 2:\n        return n\n    return fib(n - 1) + fib(n - 2)\n"


def test_explain_detects_language_and_uses_explain_prompt(client, make_user, fake_llm):
    _, h = make_user()
    r = client.post("/api/v1/code/explain", headers=h, json={"code": PY_CODE})
    assert r.status_code == 200, r.text
    body = r.json()
    assert body["detected_language"] == "python"
    assert body["conversation_title"] == "Explain: def fib(n):"
    assert body["user_message"]["mode"] == "explain"
    system = fake_llm.last_system
    for section in ("Line-by-line explanation", "Functions and classes", "Complexity"):
        assert section in system
    assert "```python" in fake_llm.last_turns[-1].content
    assert "CONTEXT:" not in fake_llm.last_turns[-1].content     # no RAG for code tools


def test_debug_includes_error_and_expected_behaviour(client, make_user, fake_llm):
    _, h = make_user()
    r = client.post("/api/v1/code/debug", headers=h, json={
        "code": "int main() { int *p = NULL; printf(\"%d\", *p); }",
        "error_message": "Segmentation fault (core dumped)",
        "expected_behavior": "print a number", "language": "C"})
    assert r.status_code == 200
    assert r.json()["detected_language"] == "c"
    prompt = fake_llm.last_turns[-1].content
    assert "Segmentation fault" in prompt and "print a number" in prompt
    for section in ("Root cause", "Corrected code", "What changed and why"):
        assert section in fake_llm.last_system


def test_generate_in_requested_language(client, make_user, fake_llm):
    _, h = make_user()
    r = client.post("/api/v1/code/generate", headers=h, json={
        "requirement": "Check whether a string is a palindrome ignoring case",
        "language": "Java", "notes": "no external libraries"})
    assert r.status_code == 200
    assert r.json()["detected_language"] == "java"
    assert "Sample input and output" in fake_llm.last_system
    assert "Edge cases" in fake_llm.last_system
    assert "no external libraries" in fake_llm.last_turns[-1].content


def test_code_tools_continue_a_conversation(client, make_user, fake_llm):
    _, h = make_user()
    cid = client.post("/api/v1/code/explain", headers=h,
                      json={"code": PY_CODE}).json()["conversation_id"]
    r = client.post("/api/v1/code/debug", headers=h,
                    json={"code": PY_CODE, "error_message": "RecursionError",
                          "conversation_id": cid})
    assert r.json()["conversation_id"] == cid
    assert len(fake_llm.last_turns) == 3                         # history + new request
    msgs = client.get(f"/api/v1/conversations/{cid}/messages", headers=h).json()
    assert [m["mode"] for m in msgs] == ["explain", "explain", "debug", "debug"]


def test_code_tool_validation(client, make_user):
    _, h = make_user()
    assert client.post("/api/v1/code/explain", headers=h, json={"code": "  "}).status_code == 422
    assert client.post("/api/v1/code/explain", headers=h,
                       json={"code": "x" * 20001}).status_code == 422
    assert client.post("/api/v1/code/generate", headers=h,
                       json={"requirement": "hi"}).status_code == 422
    assert client.post("/api/v1/code/generate", headers=h,
                       json={"requirement": "sort a list", "language": "py<script>"}
                       ).status_code == 422
    assert client.post("/api/v1/code/explain", json={"code": "x"}).status_code == 401
