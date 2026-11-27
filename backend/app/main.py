"""FastAPI application entry point.

Run (from backend/ with venv active):  uvicorn app.main:app --reload
"""
import logging
import threading
import time
import uuid
from contextlib import asynccontextmanager

from fastapi import FastAPI, Request
from fastapi.middleware.cors import CORSMiddleware

from app.api.v1.router import api_router
from app.core.config import settings
from app.core.exceptions import register_exception_handlers
from app.core.logging import setup_logging

setup_logging(settings.LOG_LEVEL, settings.LOG_FILE)
logger = logging.getLogger("app")


def _warm_up() -> None:
    """Build the knowledge-base index on first run and load the embedding
    model, in the background so the API is reachable immediately."""
    try:
        from app.rag.embeddings import get_embeddings
        from app.rag.pipeline import ensure_knowledge_base
        ensure_knowledge_base()
        get_embeddings().embed_query("warm up")
        logger.info("RAG warm-up complete")
    except Exception:
        logger.exception("RAG warm-up failed (retrieval will retry on first use)")


@asynccontextmanager
async def lifespan(_: FastAPI):
    if settings.ENVIRONMENT != "test":
        if not settings.GEMINI_API_KEY:
            logger.warning("GEMINI_API_KEY is not set: AI endpoints will return 503")
        threading.Thread(target=_warm_up, name="rag-warmup", daemon=True).start()
    yield


def create_app() -> FastAPI:
    app = FastAPI(
        title=settings.APP_NAME,
        version=settings.APP_VERSION,
        description="AI-powered developer assistant: Gemini + RAG (FAISS) + MySQL.",
        lifespan=lifespan,
        docs_url="/docs",
        redoc_url="/redoc",
        openapi_url=f"{settings.API_V1_PREFIX}/openapi.json",
    )

    app.add_middleware(
        CORSMiddleware,
        allow_origins=settings.cors_origins,
        allow_credentials=True,
        allow_methods=["*"],
        allow_headers=["*"],
    )

    @app.middleware("http")
    async def log_requests(request: Request, call_next):
        request_id = uuid.uuid4().hex[:8]
        start = time.perf_counter()
        response = await call_next(request)
        ms = (time.perf_counter() - start) * 1000
        response.headers["X-Request-ID"] = request_id
        logger.info(
            "[%s] %s %s -> %s (%.1f ms)",
            request_id, request.method, request.url.path, response.status_code, ms,
        )
        return response

    register_exception_handlers(app)
    app.include_router(api_router, prefix=settings.API_V1_PREFIX)

    @app.get("/", include_in_schema=False)
    def root():
        return {"message": f"{settings.APP_NAME} API", "docs": "/docs"}

    return app


app = create_app()
