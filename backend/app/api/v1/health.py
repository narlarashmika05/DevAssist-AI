import logging

from fastapi import APIRouter, Depends
from sqlalchemy import text
from sqlalchemy.orm import Session

from app.core.config import settings
from app.db.session import get_db
from app.schemas.common import HealthResponse

router = APIRouter(tags=["health"])
logger = logging.getLogger(__name__)


@router.get("/health", response_model=HealthResponse)
def health(db: Session = Depends(get_db)) -> HealthResponse:
    """Liveness + database connectivity + AI/RAG configuration."""
    try:
        db.execute(text("SELECT 1"))
        db_status = "ok"
    except Exception as exc:  # report, don't crash the health check
        logger.error("Database health check failed: %s", exc)
        db_status = "unavailable"

    try:
        from app.rag.vector_store import get_vector_store
        kb_chunks = get_vector_store().count("kb")
    except Exception as exc:
        logger.warning("Knowledge base check failed: %r", exc)
        kb_chunks = 0

    return HealthResponse(
        status="ok" if db_status == "ok" else "degraded",
        app=settings.APP_NAME,
        version=settings.APP_VERSION,
        environment=settings.ENVIRONMENT,
        database=db_status,
        ai_configured=bool(settings.GEMINI_API_KEY),
        llm_model=settings.GEMINI_MODEL,
        embedding_model=settings.EMBEDDING_MODEL,
        knowledge_base_chunks=kb_chunks,
    )
