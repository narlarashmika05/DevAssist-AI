"""Ingestion side of the RAG pipeline (steps 1-5) for uploaded documents and
the built-in knowledge base."""
import logging
from pathlib import Path

from app.core.config import settings
from app.rag.loader import load_file
from app.rag.splitter import split_documents
from app.rag.vector_store import get_vector_store, user_namespace

logger = logging.getLogger(__name__)


def vector_ids(document_id: int, chunk_count: int) -> list[str]:
    return [f"doc{document_id}-{i}" for i in range(chunk_count)]


def index_user_document(*, user_id: int, document_id: int, path: Path,
                        source_name: str, subject: str | None) -> tuple[int, int]:
    """Load -> extract -> split -> embed -> store. Returns (page_count, chunk_count)."""
    pages = load_file(path)                                   # steps 1-2
    page_count = pages[0].metadata.get("page_count") or len(pages)
    chunks = split_documents(pages)                           # step 3
    for c in chunks:
        c.metadata.update({
            "scope": "document", "user_id": user_id, "document_id": document_id,
            "source": source_name, "subject": subject,
        })
        c.metadata.pop("page_count", None)
        c.metadata.pop("title", None)
    ids = vector_ids(document_id, len(chunks))
    get_vector_store().add(user_namespace(user_id), chunks, ids)  # steps 4-5
    logger.info("Indexed document %s for user %s: %d pages, %d chunks",
                document_id, user_id, page_count, len(chunks))
    return page_count, len(chunks)


def remove_user_document(*, user_id: int, document_id: int, chunk_count: int) -> int:
    return get_vector_store().delete(user_namespace(user_id),
                                     vector_ids(document_id, chunk_count))


def build_knowledge_base(kb_dir: Path | None = None) -> dict[str, int]:
    """(Re)build the shared 'kb' index from Markdown files.
    File name = subject, e.g. knowledge_base/python.md -> subject "python"."""
    kb_dir = kb_dir or settings.KNOWLEDGE_BASE_DIR
    store = get_vector_store()
    store.drop("kb")
    stats: dict[str, int] = {}
    for path in sorted(kb_dir.glob("*.md")):
        subject = path.stem.lower()
        chunks = split_documents(load_file(path))
        for c in chunks:
            c.metadata.update({"scope": "kb", "source": path.name, "subject": subject})
        store.add("kb", chunks, [f"kb-{subject}-{i}" for i in range(len(chunks))])
        stats[subject] = len(chunks)
    logger.info("Knowledge base built: %s", stats)
    return stats


def ensure_knowledge_base() -> None:
    """Build the KB index on first start if it does not exist yet."""
    if get_vector_store().count("kb") == 0 and settings.KNOWLEDGE_BASE_DIR.exists():
        build_knowledge_base()
