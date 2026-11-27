from typing import get_args

from fastapi import APIRouter, Depends, File, Form, Response, UploadFile, status
from sqlalchemy.orm import Session

from app.api.deps import get_current_user
from app.core.exceptions import AppError
from app.db.session import get_db
from app.models import User
from app.rag.retriever import retrieve
from app.schemas.chat import Subject
from app.schemas.common import ErrorResponse
from app.schemas.document import DocumentOut, SearchRequest, SearchResponse, SearchResult
from app.services import document_service

router = APIRouter(tags=["documents"])
SUBJECTS = set(get_args(Subject))


@router.post("/documents", response_model=DocumentOut, status_code=status.HTTP_201_CREATED,
             responses={413: {"model": ErrorResponse}, 415: {"model": ErrorResponse},
                        422: {"model": ErrorResponse}})
def upload_document(
    file: UploadFile = File(..., description="PDF, Markdown or text file"),
    subject: str | None = Form(default=None, description="Optional subject tag, e.g. python"),
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    """Upload a technical document: text is extracted, chunked, embedded and
    stored in your private FAISS index. Then ask questions with
    POST /chat (scope='documents' or document_ids=[...])."""
    subject = (subject or "").strip().lower() or None
    if subject and subject not in SUBJECTS:
        raise AppError(422, f"subject must be one of: {', '.join(sorted(SUBJECTS))}")
    return document_service.upload(db, current_user, file, subject)


@router.get("/documents", response_model=list[DocumentOut])
def list_documents(current_user: User = Depends(get_current_user),
                   db: Session = Depends(get_db)):
    return document_service.list_for_user(db, current_user.id)


@router.get("/documents/{document_id}", response_model=DocumentOut,
            responses={404: {"model": ErrorResponse}})
def get_document(document_id: int, current_user: User = Depends(get_current_user),
                 db: Session = Depends(get_db)):
    return document_service.get_owned(db, current_user.id, document_id)


@router.delete("/documents/{document_id}", status_code=status.HTTP_204_NO_CONTENT,
               responses={404: {"model": ErrorResponse}})
def delete_document(document_id: int, current_user: User = Depends(get_current_user),
                    db: Session = Depends(get_db)):
    """Deletes the file, its vectors and its database record."""
    document_service.delete(db, current_user.id, document_id)
    return Response(status_code=status.HTTP_204_NO_CONTENT)


@router.post("/search", response_model=SearchResponse, tags=["search"])
def semantic_search(data: SearchRequest, current_user: User = Depends(get_current_user),
                    db: Session = Depends(get_db)):
    """Semantic (vector) search over the knowledge base and/or your documents.
    No LLM call: returns the matching passages with scores and page references."""
    document_service.validate_document_ids(db, current_user.id, data.document_ids)
    scope = "documents" if data.document_ids else data.scope
    chunks = retrieve(data.query, current_user.id, scope=scope, subject=data.subject,
                      document_ids=data.document_ids, top_k=data.top_k)
    results = [SearchResult(**c.to_dict()) for c in chunks]
    return SearchResponse(query=data.query, count=len(results), results=results)
