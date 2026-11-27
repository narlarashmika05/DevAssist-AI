"""Module 2: profile management + per-user data isolation."""
from tests.conftest import DEFAULT_PASSWORD, login

ME = "/api/v1/users/me"
PASSWORD = "/api/v1/users/me/password"


def test_get_profile(client, make_user):
    user, headers = make_user("alice")
    r = client.get(ME, headers=headers)
    assert r.status_code == 200
    assert r.json()["id"] == user["id"]
    assert "password_hash" not in r.json()


def test_each_token_only_sees_its_own_user(client, make_user):
    alice, alice_h = make_user("alice")
    bob, bob_h = make_user("bob")
    assert client.get(ME, headers=alice_h).json()["id"] == alice["id"]
    assert client.get(ME, headers=bob_h).json()["id"] == bob["id"]


def test_update_profile_partial(client, make_user):
    _, headers = make_user("alice")
    r = client.patch(ME, headers=headers,
                     json={"full_name": "  Alice Smith  ", "preferred_language": "Python"})
    assert r.status_code == 200
    assert r.json()["full_name"] == "Alice Smith"
    assert r.json()["preferred_language"] == "Python"

    # Omitted fields stay unchanged
    r = client.patch(ME, headers=headers, json={"preferred_language": "Java"})
    assert r.json()["full_name"] == "Alice Smith"
    assert r.json()["preferred_language"] == "Java"


def test_update_email(client, make_user):
    _, headers = make_user("alice")
    r = client.patch(ME, headers=headers, json={"email": "New@Example.com"})
    assert r.status_code == 200
    assert r.json()["email"] == "new@example.com"
    assert login(client, "new@example.com").status_code == 200


def test_update_email_conflict_and_invalid(client, make_user):
    make_user("bob")
    _, headers = make_user("alice")
    assert client.patch(ME, headers=headers, json={"email": "bob@example.com"}).status_code == 409
    assert client.patch(ME, headers=headers, json={"email": "nope"}).status_code == 422
    assert client.patch(ME, headers=headers, json={"email": None}).status_code == 422


def test_update_requires_auth(client):
    assert client.patch(ME, json={"full_name": "x"}).status_code == 401


def test_change_password_flow(client, make_user):
    _, headers = make_user("alice")
    r = client.put(PASSWORD, headers=headers,
                   json={"current_password": DEFAULT_PASSWORD, "new_password": "NewPass456"})
    assert r.status_code == 204
    assert login(client, "alice", DEFAULT_PASSWORD).status_code == 401
    assert login(client, "alice", "NewPass456").status_code == 200


def test_delete_account_removes_everything(client, make_user):
    from app.core.config import settings
    from app.rag.vector_store import get_vector_store

    user, h = make_user("alice")
    _, bob = make_user("bob")
    client.post("/api/v1/documents", headers=h,
                files={"file": ("n.txt", b"Notes about hash tables and buckets.", "text/plain")})
    client.post("/api/v1/chat", headers=h, json={"message": "hello", "use_rag": False})
    client.post("/api/v1/chat", headers=bob, json={"message": "bob's", "use_rag": False})

    assert client.delete(ME, headers=h).status_code == 204
    assert client.get(ME, headers=h).status_code == 401
    assert login(client, "alice").status_code == 401
    assert get_vector_store().count(f"user_{user['id']}") == 0
    assert not (settings.DATA_DIR / "uploads" / f"user_{user['id']}").exists()
    assert client.get("/api/v1/conversations", headers=bob).json()["total"] == 1  # others untouched


def test_change_password_errors(client, make_user):
    _, headers = make_user("alice")
    wrong = client.put(PASSWORD, headers=headers,
                       json={"current_password": "Wrong999", "new_password": "NewPass456"})
    assert wrong.status_code == 400
    same = client.put(PASSWORD, headers=headers,
                      json={"current_password": DEFAULT_PASSWORD, "new_password": DEFAULT_PASSWORD})
    assert same.status_code == 400
    weak = client.put(PASSWORD, headers=headers,
                      json={"current_password": DEFAULT_PASSWORD, "new_password": "weakpass"})
    assert weak.status_code == 422
