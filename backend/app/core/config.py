"""Application settings loaded from environment variables / backend/.env.

Every secret (DB password, JWT secret, Gemini key) lives in .env, never in code.
"""
from functools import lru_cache
from pathlib import Path

from pydantic import Field
from pydantic_settings import BaseSettings, SettingsConfigDict
from sqlalchemy.engine import URL

BACKEND_DIR = Path(__file__).resolve().parents[2]


class Settings(BaseSettings):
    # Real environment variables override values from backend/.env
    # (the test suite uses this to switch to the devassist_test database).
    model_config = SettingsConfigDict(
        env_file=BACKEND_DIR / ".env", env_file_encoding="utf-8", extra="ignore"
    )

    # --- App ---
    APP_NAME: str = "AI Developer Assistant"
    APP_VERSION: str = "0.1.0"
    ENVIRONMENT: str = "development"  # development | test | production
    LOG_LEVEL: str = "INFO"
    LOG_FILE: str | None = None        # e.g. data/logs/app.log for a rotating file log
    API_V1_PREFIX: str = "/api/v1"

    # Comma-separated in .env, e.g. "http://localhost:5173,http://127.0.0.1:5173".
    # Kept as a plain string (pydantic-settings would try to JSON-decode a list
    # field); use settings.cors_origins for the parsed list.
    CORS_ORIGINS: str = "http://localhost:5173"

    # --- Database (MySQL) ---
    DB_HOST: str = "localhost"
    DB_PORT: int = 3306
    DB_USER: str = "devassist_user"
    DB_PASSWORD: str = ""
    DB_NAME: str = "devassist"
    DB_ECHO: bool = False

    # --- Auth (JWT) ---
    # Required, no default: the app refuses to start without a strong secret.
    JWT_SECRET_KEY: str = Field(min_length=32)
    JWT_ALGORITHM: str = "HS256"
    ACCESS_TOKEN_EXPIRE_MINUTES: int = 60
    LOGIN_RATE_LIMIT_PER_MINUTE: int = 10  # per IP + username; 0 disables

    # --- LLM (Gemini) ---
    GEMINI_API_KEY: str = ""            # empty -> AI endpoints return 503
    GEMINI_MODEL: str = "gemini-3.8-flash"
    # Comma-separated backups tried when the main model is overloaded/rate-limited
    GEMINI_FALLBACK_MODELS: str = "gemini-3.5-flash-lite"
    GEMINI_TEMPERATURE: float = 0.3
    GEMINI_MAX_OUTPUT_TOKENS: int = 4096
    GEMINI_TIMEOUT_SECONDS: int = 45    # per attempt
    GEMINI_TOTAL_TIMEOUT_SECONDS: int = 100  # whole request; keep < frontend's 120 s
    GEMINI_MAX_RETRIES: int = 2         # retries on 429 / 5xx / network errors (last model only)
    GEMINI_MODEL_COOLDOWN_SECONDS: int = 300  # skip a failing model for this long
    CHAT_HISTORY_MESSAGES: int = 10     # previous messages sent as context

    # --- RAG ---
    DATA_DIR: Path = BACKEND_DIR / "data"          # uploads + FAISS indexes
    KNOWLEDGE_BASE_DIR: Path = BACKEND_DIR / "knowledge_base"
    EMBEDDING_MODEL: str = "sentence-transformers/all-MiniLM-L6-v2"
    RERANKER_MODEL: str = "cross-encoder/ms-marco-MiniLM-L-6-v2"
    RAG_RERANK: bool = True
    CHUNK_SIZE: int = 900
    CHUNK_OVERLAP: int = 150
    RAG_TOP_K: int = 4                  # chunks passed to the LLM
    RAG_FETCH_K: int = 20               # candidates fetched before filtering/rerank
    RAG_MIN_SCORE: float = 0.35         # cosine similarity cut-off (0..1)
    RAG_SUBJECT_BOOST: float = 0.05     # bonus when chunk subject == detected subject
    MAX_UPLOAD_MB: int = 20

    @property
    def gemini_fallback_models(self) -> list[str]:
        return [m.strip() for m in self.GEMINI_FALLBACK_MODELS.split(",") if m.strip()]

    @property
    def cors_origins(self) -> list[str]:
        return [o.strip() for o in self.CORS_ORIGINS.split(",") if o.strip()]

    @property
    def database_url(self) -> URL:
        # URL.create escapes special characters in the password safely.
        return URL.create(
            drivername="mysql+pymysql",
            username=self.DB_USER,
            password=self.DB_PASSWORD,
            host=self.DB_HOST,
            port=self.DB_PORT,
            database=self.DB_NAME,
            query={"charset": "utf8mb4"},
        )


@lru_cache
def get_settings() -> Settings:
    return Settings()


settings = get_settings()
