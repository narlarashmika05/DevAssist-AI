from datetime import date, datetime

from pydantic import BaseModel


class LabelCount(BaseModel):
    label: str
    count: int


class DayCount(BaseModel):
    day: date
    count: int


class RecentItem(BaseModel):
    conversation_id: int
    conversation_title: str
    question: str
    mode: str
    language: str | None
    topic: str | None
    created_at: datetime


class AnalyticsSummary(BaseModel):
    total_questions: int
    total_conversations: int
    total_documents: int
    questions_last_7_days: int
    avg_response_ms: int | None
    rag_answers_with_sources: int
    modes: list[LabelCount]
    top_languages: list[LabelCount]
    top_topics: list[LabelCount]
    daily_activity: list[DayCount]     # last 14 days, zero-filled
    recent_activity: list[RecentItem]
