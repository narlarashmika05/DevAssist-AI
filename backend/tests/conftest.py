"""Test setup.

- Every test runs against the devassist_test database (env vars override .env,
  so we set them BEFORE any `app` module is imported).
- FAISS indexes and uploads go to a throw-away temp directory.
- Gemini is replaced by FakeLLM: tests never need an API key or network.
- Embedding / reranker models are the real local ones (offline, from HF cache).
"""
import os
import shutil
import tempfile

_TMP_DATA = tempfile.mkdtemp(prefix="devassist_test_")
os.environ["DB_NAME"] = "devassist_test"
os.environ["ENVIRONMENT"] = "test"
os.environ["JWT_SECRET_KEY"] = "test-only-secret-key-that-is-long-enough-1234567890"
os.environ["DATA_DIR"] = _TMP_DATA
os.environ["GEMINI_API_KEY"] = ""
os.environ["LOG_FILE"] = ""
os.environ.setdefault("HF_HUB_OFFLINE", "1")          # models come from the local cache
os.environ.setdefault("TRANSFORMERS_OFFLINE", "1")

import pytest  # noqa: E402
from fastapi.testclient import TestClient  # noqa: E402

import app.models  # noqa: E402,F401  (register tables)
from app.ai.llm import LLMResult, get_llm  # noqa: E402
from app.api.v1.auth import login_limiter  # noqa: E402
from app.core.config import settings  # noqa: E402
from app.db.base import Base  # noqa: E402
from app.db.session import engine  # noqa: E402
from app.main import app  # noqa: E402

assert settings.DB_NAME.endswith("_test"), "Refusing to run tests on a non-test database"


@pytest.fixture(scope="session", autouse=True)
def create_schema():
    Base.metadata.drop_all(engine)
    Base.metadata.create_all(engine)
    yield
    Base.metadata.drop_all(engine)
    shutil.rmtree(_TMP_DATA, ignore_errors=True)


@pytest.fixture(autouse=True)
def clean_state():
    """Each test starts with empty tables and a fresh login limiter."""
    login_limiter.reset()
    yield
    with engine.begin() as conn:
        for table in reversed(Base.metadata.sorted_tables):
            conn.execute(table.delete())


# ---------------- fake LLM ----------------

class FakeLLM:
    """Records every call; replies deterministically, citing [S1] when
    context was provided — like a well-behaved Gemini."""

    model = "fake-llm"

    def __init__(self):
        self.calls: list[tuple[str, list]] = []
        self.reply: str | None = None
        self.error: Exception | None = None

    def generate(self, system, turns):
        self.calls.append((system, turns))
        if self.error:
            raise self.error
        if self.reply:
            text = self.reply
        elif "CONTEXT:" in turns[-1].content:
            text = "Here is the answer, based on the documentation [S1]."
        else:
            text = "Here is the answer from general knowledge."
        return LLMResult(text=text, model=self.model, latency_ms=12)

    @property
    def last_system(self) -> str:
        return self.calls[-1][0]

    @property
    def last_turns(self) -> list:
        return self.calls[-1][1]


@pytest.fixture(autouse=True)
def fake_llm():
    fake = FakeLLM()
    app.dependency_overrides[get_llm] = lambda: fake
    yield fake
    app.dependency_overrides.pop(get_llm, None)


@pytest.fixture(scope="session")
def kb_index():
    """Build the real knowledge-base index once per test session."""
    from app.rag.pipeline import build_knowledge_base
    return build_knowledge_base()


# ---------------- HTTP helpers ----------------

@pytest.fixture
def client() -> TestClient:
    return TestClient(app)


DEFAULT_PASSWORD = "Secret123"


def register(client, username="alice", email=None, password=DEFAULT_PASSWORD, **extra):
    body = {"username": username, "email": email or f"{username}@example.com",
            "password": password, **extra}
    return client.post("/api/v1/auth/register", json=body)


def login(client, username="alice", password=DEFAULT_PASSWORD):
    return client.post("/api/v1/auth/login", json={"username": username, "password": password})


@pytest.fixture
def make_user(client):
    """Register + login; returns (user_json, auth_headers)."""
    def _make(username="alice", password=DEFAULT_PASSWORD):
        assert register(client, username, password=password).status_code == 201
        r = login(client, username, password)
        assert r.status_code == 200, r.text
        data = r.json()
        return data["user"], {"Authorization": f"Bearer {data['access_token']}"}
    return _make
