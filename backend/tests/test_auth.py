"""Module 2: registration, login, JWT validation, logout."""
from datetime import datetime, timedelta, timezone

import jwt
from sqlalchemy import select

from app.core.config import settings
from app.db.session import SessionLocal
from app.models import RevokedToken, User
from tests.conftest import DEFAULT_PASSWORD, login, register

ME = "/api/v1/users/me"


# ---------- registration ----------

def test_register_success_hides_password(client):
    r = register(client, "alice", full_name="Alice A")
    assert r.status_code == 201
    body = r.json()
    assert body["username"] == "alice"
    assert body["email"] == "alice@example.com"
    assert body["full_name"] == "Alice A"
    assert "password" not in body and "password_hash" not in body


def test_password_stored_as_argon2_hash(client):
    register(client, "alice")
    with SessionLocal() as db:
        user = db.scalar(select(User).where(User.username == "alice"))
    assert user.password_hash.startswith("$argon2id$")
    assert DEFAULT_PASSWORD not in user.password_hash


def test_register_duplicate_username(client):
    register(client, "alice")
    r = register(client, "alice", email="other@example.com")
    assert r.status_code == 409
    assert r.json() == {"detail": "Username is already registered", "code": "CONFLICT"}


def test_register_duplicate_email_case_insensitive(client):
    register(client, "alice", email="alice@example.com")
    r = register(client, "alice2", email="ALICE@Example.com")
    assert r.status_code == 409
    assert "Email" in r.json()["detail"]


def test_register_validation_errors(client):
    cases = [
        {"username": "ab", "email": "a@example.com", "password": "Secret123"},      # short username
        {"username": "bad name!", "email": "a@example.com", "password": "Secret123"},  # bad chars
        {"username": "alice", "email": "not-an-email", "password": "Secret123"},
        {"username": "alice", "email": "a@example.com", "password": "short1"},     # < 8 chars
        {"username": "alice", "email": "a@example.com", "password": "lettersonly"},  # no digit
        {"username": "alice", "email": "a@example.com", "password": "12345678"},   # no letter
        {"username": "alice", "email": "a@example.com"},                           # missing
    ]
    for body in cases:
        r = client.post("/api/v1/auth/register", json=body)
        assert r.status_code == 422, body
        assert r.json()["code"] == "VALIDATION_ERROR"


# ---------- login ----------

def test_login_with_username_and_email(client):
    register(client, "alice")
    for ident in ("alice", "alice@example.com", "ALICE@EXAMPLE.COM"):
        r = login(client, ident)
        assert r.status_code == 200, ident
        data = r.json()
        assert data["token_type"] == "bearer"
        assert data["expires_in"] == settings.ACCESS_TOKEN_EXPIRE_MINUTES * 60
        assert data["user"]["username"] == "alice"


def test_login_wrong_password_and_unknown_user_same_error(client):
    register(client, "alice")
    wrong = login(client, "alice", "Wrong1234")
    unknown = login(client, "nobody", "Wrong1234")
    assert wrong.status_code == unknown.status_code == 401
    assert wrong.json() == unknown.json()  # don't reveal which usernames exist


def test_swagger_form_login(client):
    register(client, "alice")
    r = client.post("/api/v1/auth/token",
                    data={"username": "alice", "password": DEFAULT_PASSWORD})
    assert r.status_code == 200
    assert r.json()["access_token"]


def test_disabled_account_cannot_login(client):
    register(client, "alice")
    with SessionLocal() as db:
        db.scalar(select(User).where(User.username == "alice")).is_active = False
        db.commit()
    assert login(client, "alice").status_code == 403


def test_failed_logins_are_rate_limited(client):
    register(client, "alice")
    limit = settings.LOGIN_RATE_LIMIT_PER_MINUTE
    for _ in range(limit):
        assert login(client, "alice", "Wrong1234").status_code == 401
    blocked = login(client, "alice", "Wrong1234")
    assert blocked.status_code == 429
    assert "retry-after" in blocked.headers
    # even the correct password is blocked during the lock-out window
    assert login(client, "alice").status_code == 429
    # other usernames are unaffected
    register(client, "bob")
    assert login(client, "bob").status_code == 200


# ---------- protected routes / token validation ----------

def test_protected_route_requires_token(client):
    r = client.get(ME)
    assert r.status_code == 401
    assert r.json()["detail"] == "Not authenticated"


def test_valid_token_grants_access(client, make_user):
    _, headers = make_user("alice")
    r = client.get(ME, headers=headers)
    assert r.status_code == 200
    assert r.json()["username"] == "alice"


def _forge(user_id: int, key: str, exp_delta: timedelta, alg="HS256", **extra):
    now = datetime.now(timezone.utc)
    payload = {"sub": str(user_id), "jti": "x" * 32, "iat": now,
               "exp": now + exp_delta, "type": "access", **extra}
    return jwt.encode(payload, key, algorithm=alg)


def test_rejects_garbage_expired_and_forged_tokens(client, make_user):
    user, _ = make_user("alice")
    bad_tokens = {
        "garbage": "not.a.jwt",
        "expired": _forge(user["id"], settings.JWT_SECRET_KEY, timedelta(minutes=-1)),
        "wrong key": _forge(user["id"], "attacker-key-" + "z" * 40, timedelta(minutes=5)),
        "wrong type": _forge(user["id"], settings.JWT_SECRET_KEY, timedelta(minutes=5),
                             type="refresh"),
        "unknown user": _forge(999999, settings.JWT_SECRET_KEY, timedelta(minutes=5)),
    }
    for name, token in bad_tokens.items():
        r = client.get(ME, headers={"Authorization": f"Bearer {token}"})
        assert r.status_code == 401, name
    expired = client.get(ME, headers={"Authorization": f"Bearer {bad_tokens['expired']}"})
    assert expired.json()["detail"] == "Token has expired"


def test_rejects_alg_none_token(client, make_user):
    user, _ = make_user("alice")
    token = jwt.encode(
        {"sub": str(user["id"]), "jti": "y" * 32, "type": "access",
         "iat": datetime.now(timezone.utc),
         "exp": datetime.now(timezone.utc) + timedelta(minutes=5)},
        key=None, algorithm="none",
    )
    assert client.get(ME, headers={"Authorization": f"Bearer {token}"}).status_code == 401


# ---------- logout ----------

def test_logout_revokes_token(client, make_user):
    _, headers = make_user("alice")
    assert client.post("/api/v1/auth/logout", headers=headers).status_code == 204

    r = client.get(ME, headers=headers)
    assert r.status_code == 401
    assert r.json()["detail"] == "Token has been revoked"

    # A fresh login still works
    new_token = login(client, "alice").json()["access_token"]
    assert client.get(ME, headers={"Authorization": f"Bearer {new_token}"}).status_code == 200


def test_logout_twice_and_without_token(client, make_user):
    _, headers = make_user("alice")
    client.post("/api/v1/auth/logout", headers=headers)
    assert client.post("/api/v1/auth/logout", headers=headers).status_code == 401
    assert client.post("/api/v1/auth/logout").status_code == 401


def test_logout_cleans_up_expired_revocations(client, make_user):
    user, headers = make_user("alice")
    with SessionLocal() as db:
        db.add(RevokedToken(jti="old" * 10, user_id=user["id"],
                            expires_at=datetime(2000, 1, 1)))
        db.commit()
    client.post("/api/v1/auth/logout", headers=headers)
    with SessionLocal() as db:
        jtis = db.scalars(select(RevokedToken.jti)).all()
    assert "old" * 10 not in jtis and len(jtis) == 1
