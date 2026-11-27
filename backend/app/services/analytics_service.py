"""Per-user usage statistics for the dashboard (Module 14)."""
from datetime import date, datetime, timedelta

from sqlalchemy import func, select
from sqlalchemy.orm import Session

from app.models import Conversation, Document, Message
from app.schemas.analytics import AnalyticsSummary, DayCount, LabelCount, RecentItem


def _group(db: Session, user_id: int, column, limit: int = 8) -> list[LabelCount]:
    rows = db.execute(
        select(column, func.count(Message.id).label("n"))
        .where(Message.user_id == user_id, Message.role == "user", column.is_not(None))
        .group_by(column).order_by(func.count(Message.id).desc(), column).limit(limit)
    ).all()
    return [LabelCount(label=label, count=n) for label, n in rows]


def summary(db: Session, user_id: int, days: int = 14) -> AnalyticsSummary:
    q_user = (Message.user_id == user_id, Message.role == "user")
    total_q = db.scalar(select(func.count(Message.id)).where(*q_user)) or 0
    total_c = db.scalar(select(func.count(Conversation.id))
                        .where(Conversation.user_id == user_id)) or 0
    total_d = db.scalar(select(func.count(Document.id))
                        .where(Document.user_id == user_id)) or 0
    week_ago = datetime.now() - timedelta(days=7)
    last7 = db.scalar(select(func.count(Message.id))
                      .where(*q_user, Message.created_at >= week_ago)) or 0
    avg_ms = db.scalar(select(func.avg(Message.latency_ms))
                       .where(Message.user_id == user_id, Message.role == "assistant"))
    with_sources = db.scalar(select(func.count(Message.id)).where(
        Message.user_id == user_id, Message.role == "assistant",
        Message.sources.is_not(None))) or 0

    # Daily activity, zero-filled
    start = date.today() - timedelta(days=days - 1)
    day_col = func.date(Message.created_at)
    rows = db.execute(select(day_col, func.count(Message.id))
                      .where(*q_user, Message.created_at >= datetime.combine(start, datetime.min.time()))
                      .group_by(day_col)).all()
    by_day = {(d if isinstance(d, date) else date.fromisoformat(str(d))): n for d, n in rows}
    daily = [DayCount(day=start + timedelta(days=i), count=by_day.get(start + timedelta(days=i), 0))
             for i in range(days)]

    recent_rows = db.execute(
        select(Message, Conversation.title)
        .join(Conversation, Conversation.id == Message.conversation_id)
        .where(*q_user).order_by(Message.id.desc()).limit(10)
    ).all()
    recent = [RecentItem(conversation_id=m.conversation_id, conversation_title=title,
                         question=" ".join(m.content.split())[:200], mode=m.mode,
                         language=m.language, topic=m.topic, created_at=m.created_at)
              for m, title in recent_rows]

    return AnalyticsSummary(
        total_questions=total_q, total_conversations=total_c, total_documents=total_d,
        questions_last_7_days=last7, avg_response_ms=int(avg_ms) if avg_ms else None,
        rag_answers_with_sources=with_sources,
        modes=_group(db, user_id, Message.mode),
        top_languages=_group(db, user_id, Message.language),
        top_topics=_group(db, user_id, Message.topic),
        daily_activity=daily, recent_activity=recent,
    )
