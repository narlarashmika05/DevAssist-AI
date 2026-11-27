"""Modules 6, 8, 13: conversation CRUD, history, search, rename, pin, folders, isolation."""
CONV = "/api/v1/conversations"


def _chat(client, h, msg, cid=None):
    body = {"message": msg, "use_rag": False}
    if cid:
        body["conversation_id"] = cid
    r = client.post("/api/v1/chat", headers=h, json=body)
    assert r.status_code == 200, r.text
    return r.json()["conversation_id"]


def test_create_and_get_empty_conversation(client, make_user):
    _, h = make_user()
    r = client.post(CONV, headers=h, json={"title": "  My   SQL notes "})
    assert r.status_code == 201
    conv = r.json()
    assert conv["title"] == "My SQL notes" and conv["message_count"] == 0
    assert client.get(f"{CONV}/{conv['id']}", headers=h).json()["id"] == conv["id"]
    # default title
    assert client.post(CONV, headers=h, json={}).json()["title"] == "New conversation"


def test_list_orders_by_recent_activity_with_counts(client, make_user):
    _, h = make_user()
    c1 = _chat(client, h, "First question about stacks")
    c2 = _chat(client, h, "Second question about queues")
    _chat(client, h, "follow-up on stacks", c1)          # c1 becomes most recent
    data = client.get(CONV, headers=h).json()
    assert data["total"] == 2
    assert [c["id"] for c in data["items"]] == [c1, c2]
    assert data["items"][0]["message_count"] == 4
    assert data["items"][0]["last_message_preview"].startswith("Here is the answer")


def test_message_history_pagination(client, make_user):
    _, h = make_user()
    cid = _chat(client, h, "q1")
    for i in range(2, 5):
        _chat(client, h, f"q{i}", cid)
    all_msgs = client.get(f"{CONV}/{cid}/messages", headers=h).json()
    assert len(all_msgs) == 8
    assert [m["content"] for m in all_msgs if m["role"] == "user"] == ["q1", "q2", "q3", "q4"]
    last_two = client.get(f"{CONV}/{cid}/messages?limit=2", headers=h).json()
    assert [m["id"] for m in last_two] == [m["id"] for m in all_msgs[-2:]]
    older = client.get(f"{CONV}/{cid}/messages?limit=2&before_id={last_two[0]['id']}",
                       headers=h).json()
    assert [m["id"] for m in older] == [m["id"] for m in all_msgs[-4:-2]]


def test_search_matches_title_and_message_text(client, make_user):
    _, h = make_user()
    c1 = _chat(client, h, "Explain Python decorators")
    c2 = _chat(client, h, "Something else entirely")
    _chat(client, h, "what about memoization with lru_cache?", c2)
    assert [c["id"] for c in client.get(f"{CONV}?q=decorators", headers=h).json()["items"]] == [c1]
    assert [c["id"] for c in client.get(f"{CONV}?q=LRU_CACHE", headers=h).json()["items"]] == [c2]
    assert client.get(f"{CONV}?q=%25", headers=h).json()["total"] == 0   # % is literal


def test_rename_and_pin(client, make_user):
    _, h = make_user()
    c1 = _chat(client, h, "older chat")
    c2 = _chat(client, h, "newer chat")
    r = client.patch(f"{CONV}/{c1}", headers=h, json={"title": "Renamed", "is_pinned": True})
    assert r.status_code == 200
    assert r.json()["title"] == "Renamed" and r.json()["is_pinned"] is True
    ids = [c["id"] for c in client.get(CONV, headers=h).json()["items"]]
    assert ids == [c1, c2]                                   # pinned first
    assert client.get(f"{CONV}?pinned=true", headers=h).json()["total"] == 1
    assert client.patch(f"{CONV}/{c1}", headers=h, json={"title": "   "}).status_code == 422


def test_delete_conversation_cascades_messages(client, make_user):
    _, h = make_user()
    cid = _chat(client, h, "to be deleted")
    assert client.delete(f"{CONV}/{cid}", headers=h).status_code == 204
    assert client.get(f"{CONV}/{cid}", headers=h).status_code == 404
    assert client.get(f"{CONV}/{cid}/messages", headers=h).status_code == 404
    assert client.delete(f"{CONV}/{cid}", headers=h).status_code == 404


def test_user_isolation_everywhere(client, make_user):
    _, alice = make_user("alice")
    _, bob = make_user("bob")
    cid = _chat(client, alice, "alice's private question")
    assert client.get(CONV, headers=bob).json()["total"] == 0
    assert client.get(f"{CONV}?q=private", headers=bob).json()["total"] == 0
    for method, url, kw in [
        ("get", f"{CONV}/{cid}", {}),
        ("get", f"{CONV}/{cid}/messages", {}),
        ("patch", f"{CONV}/{cid}", {"json": {"title": "hacked"}}),
        ("delete", f"{CONV}/{cid}", {}),
    ]:
        assert getattr(client, method)(url, headers=bob, **kw).status_code == 404, url
    assert client.get(f"{CONV}/{cid}", headers=alice).json()["title"] != "hacked"


def test_folders_organise_conversations(client, make_user):
    _, h = make_user()
    f = client.post("/api/v1/folders", headers=h, json={"name": "Interview prep"})
    assert f.status_code == 201
    fid = f.json()["id"]
    assert client.post("/api/v1/folders", headers=h,
                       json={"name": "Interview prep"}).status_code == 409

    c1 = _chat(client, h, "in folder")
    c2 = _chat(client, h, "not in folder")
    assert client.patch(f"{CONV}/{c1}", headers=h, json={"folder_id": fid}).json()["folder_id"] == fid
    assert [c["id"] for c in client.get(f"{CONV}?folder_id={fid}", headers=h).json()["items"]] == [c1]
    assert [c["id"] for c in client.get(f"{CONV}?unfiled=true", headers=h).json()["items"]] == [c2]
    assert client.get("/api/v1/folders", headers=h).json()[0]["conversation_count"] == 1

    renamed = client.patch(f"/api/v1/folders/{fid}", headers=h, json={"name": "DSA"})
    assert renamed.json()["name"] == "DSA"

    # remove from folder
    assert client.patch(f"{CONV}/{c1}", headers=h, json={"folder_id": None}).json()["folder_id"] is None
    client.patch(f"{CONV}/{c1}", headers=h, json={"folder_id": fid})
    # deleting the folder keeps the conversation
    assert client.delete(f"/api/v1/folders/{fid}", headers=h).status_code == 204
    assert client.get(f"{CONV}/{c1}", headers=h).json()["folder_id"] is None


def test_cannot_use_another_users_folder(client, make_user):
    _, alice = make_user("alice")
    _, bob = make_user("bob")
    fid = client.post("/api/v1/folders", headers=alice, json={"name": "A"}).json()["id"]
    cid = _chat(client, bob, "bob chat")
    assert client.patch(f"{CONV}/{cid}", headers=bob, json={"folder_id": fid}).status_code == 404
    assert client.delete(f"/api/v1/folders/{fid}", headers=bob).status_code == 404
