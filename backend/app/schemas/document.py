from datetime import datetime

from pydantic import BaseModel, ConfigDict, Field, field_validator

from app.schemas.chat import Scope, Subject


class DocumentOut(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: int
    original_name: str
    mime_type: str
    size_bytes: int
    subject: str | None
    page_count: int
    chunk_count: int
    status: str
    error: str | None
    created_at: datetime


class SearchRequest(BaseModel):
    query: str = Field(min_length=1, max_length=1000)
    scope: Scope = "all"
    subject: Subject | None = None
    document_ids: list[int] | None = Field(default=None, max_length=20)
    top_k: int = Field(default=5, ge=1, le=20)

    @field_validator("query")
    @classmethod
    def not_blank(cls, v: str) -> str:
        if not v.strip():
            raise ValueError("Query cannot be empty")
        return v.strip()


class SearchResult(BaseModel):
    text: str
    score: float
    rerank_score: float | None = None
    scope: str
    source: str
    page: int | None = None
    section: str | None = None
    subject: str | None = None
    document_id: int | None = None
    chunk_index: int | None = None


class SearchResponse(BaseModel):
    query: str
    count: int
    results: list[SearchResult]
