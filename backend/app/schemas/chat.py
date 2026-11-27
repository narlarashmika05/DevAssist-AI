from datetime import datetime
from typing import Literal

from pydantic import BaseModel, ConfigDict, Field, field_validator

Mode = Literal["chat", "explain", "debug", "generate"]
Scope = Literal["all", "kb", "documents"]
Subject = Literal["python", "java", "c", "cpp", "javascript", "react", "sql", "dsa",
                  "dbms", "os", "networks"]


class SourceOut(BaseModel):
    label: str                    # "S1" — matches the [S1] citation in the answer
    source: str                   # file name
    scope: str                    # "kb" (built-in) | "document" (user upload)
    page: int | None = None
    section: str | None = None
    subject: str | None = None
    document_id: int | None = None
    score: float
    rerank_score: float | None = None
    snippet: str
    cited: bool = False           # True when the answer actually cites this label


class MessageOut(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: int
    conversation_id: int
    role: str
    content: str
    mode: str
    language: str | None = None
    topic: str | None = None
    sources: list[SourceOut] | None = None
    model: str | None = None
    latency_ms: int | None = None
    created_at: datetime


class ChatRequest(BaseModel):
    message: str = Field(min_length=1, max_length=8000)
    conversation_id: int | None = Field(default=None, gt=0)
    use_rag: bool = True
    scope: Scope = "all"
    subject: Subject | None = Field(default=None, description="Strict knowledge-base filter")
    document_ids: list[int] | None = Field(default=None, max_length=20)

    @field_validator("message")
    @classmethod
    def not_blank(cls, v: str) -> str:
        if not v.strip():
            raise ValueError("Message cannot be empty")
        return v.strip()


class ChatResponse(BaseModel):
    conversation_id: int
    conversation_title: str
    user_message: MessageOut
    assistant_message: MessageOut
    detected_language: str | None = None
    detected_topic: str | None = None
