"""Upload, index, list and delete user documents (Modules 4 + 12)."""
import logging
import uuid
from pathlib import Path

from fastapi import UploadFile
from sqlalchemy import select
from sqlalchemy.orm import Session

from app.core.config import settings
from app.core.exceptions import AppError
from app.models import Document, User
from app.rag import pipeline
from app.rag.loader import SUPPORTED_EXTENSIONS, ExtractionError

logger = logging.getLogger(__name__)
CHUNK = 1024 * 1024


def _user_dir(user_id: int) -> Path:
    d = settings.DATA_DIR / "uploads" / f"user_{int(user_id)}"
    d.mkdir(parents=True, exist_ok=True)
    return d


def _safe_name(name: str | None) -> str:
    base = Path(name or "document").name.strip().replace("\x00", "")
    return (base or "document")[:255]


def _save_upload(file: UploadFile, target: Path) -> int:
    """Stream to disk while enforcing the size limit (never trust Content-Length)."""
    limit = settings.MAX_UPLOAD_MB * 1024 * 1024
    size = 0
    with target.open("wb") as out:
        while True:
            block = file.file.read(CHUNK)
            if not block:
                break
            size += len(block)
            if size > limit:
                out.close()
                target.unlink(missing_ok=True)
                raise AppError(413, f"File exceeds the {settings.MAX_UPLOAD_MB} MB limit")
            out.write(block)
    return size


def upload(db: Session, user: User, file: UploadFile, subject: str | None) -> Document:
    original = _safe_name(file.filename)
    ext = Path(original).suffix.lower()
    if ext not in SUPPORTED_EXTENSIONS:
        raise AppError(415, "Unsupported file type. Upload a PDF, Markdown (.md) or text (.txt) file.",
                       "UNSUPPORTED_MEDIA_TYPE")

    stored = f"{uuid.uuid4().hex}{ext}"
    path = _user_dir(user.id) / stored
    size = _save_upload(file, path)
    if size == 0:
        path.unlink(missing_ok=True)
        raise AppError(422, "The uploaded file is empty")
    if ext == ".pdf":
        with path.open("rb") as fh:
            magic = fh.read(5)
        if magic != b"%PDF-":           # check content, not just the extension
            path.unlink(missing_ok=True)  # (file must be closed first on Windows)
            raise AppError(415, "File content is not a valid PDF", "UNSUPPORTED_MEDIA_TYPE")

    doc = Document(user_id=user.id, original_name=original, stored_name=stored,
                   mime_type=SUPPORTED_EXTENSIONS[ext], size_bytes=size, subject=subject,
                   status="processing", page_count=0, chunk_count=0)
    db.add(doc)
    db.commit()
    db.refresh(doc)

    try:
        pages, chunks = pipeline.index_user_document(
            user_id=user.id, document_id=doc.id, path=path,
            source_name=original, subject=subject)
    except ExtractionError as exc:
        _discard(db, doc, path)
        raise AppError(422, f"Could not extract text: {exc}", "EXTRACTION_FAILED")
    except Exception:
        logger.exception("Indexing failed for document %s", doc.id)
        _discard(db, doc, path)
        raise AppError(500, "Failed to process the document", "INDEXING_FAILED")

    doc.page_count, doc.chunk_count, doc.status = pages, chunks, "ready"
    db.commit()
    db.refresh(doc)
    return doc


def _discard(db: Session, doc: Document, path: Path) -> None:
    try:
        pipeline.remove_user_document(user_id=doc.user_id, document_id=doc.id,
                                      chunk_count=max(doc.chunk_count, 10000))
    except Exception:
        logger.exception("Vector cleanup failed for document %s", doc.id)
    path.unlink(missing_ok=True)
    db.delete(doc)
    db.commit()


def list_for_user(db: Session, user_id: int) -> list[Document]:
    return list(db.scalars(select(Document).where(Document.user_id == user_id)
                           .order_by(Document.created_at.desc(), Document.id.desc())))


def get_owned(db: Session, user_id: int, document_id: int) -> Document:
    doc = db.scalar(select(Document).where(Document.id == document_id,
                                           Document.user_id == user_id))
    if doc is None:
        raise AppError(404, "Document not found")
    return doc


def delete(db: Session, user_id: int, document_id: int) -> None:
    doc = get_owned(db, user_id, document_id)
    pipeline.remove_user_document(user_id=user_id, document_id=doc.id,
                                  chunk_count=doc.chunk_count)
    (_user_dir(user_id) / doc.stored_name).unlink(missing_ok=True)
    db.delete(doc)
    db.commit()


def validate_document_ids(db: Session, user_id: int, ids: list[int] | None) -> None:
    """Reject ids that are not the caller's own ready documents (404)."""
    if not ids:
        return
    owned = set(db.scalars(select(Document.id).where(
        Document.user_id == user_id, Document.id.in_(ids), Document.status == "ready")))
    missing = set(ids) - owned
    if missing:
        raise AppError(404, f"Document(s) not found: {sorted(missing)}")
