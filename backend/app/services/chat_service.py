"""One conversational turn: classify -> retrieve -> prompt -> LLM -> persist.

Used by the chat endpoint and by the code tools (explain / debug / generate),
so every interaction lands in the user's conversation history.
"""
import logging
import re
from dataclasses import dataclass

from sqlalchemy import func, select
from sqlalchemy.orm import Session

from app.ai import classifier
from app.ai.llm import ChatTurn, LLMClient
from app.ai.prompts import ContextChunk, build_system_prompt, build_user_prompt
from app.core.config import settings
from app.models import Conversation, Message, User
from app.rag.retriever import RetrievedChunk, retrieve
from app.services.conversation_service import get_owned

logger = logging.getLogger(__name__)

_CITATION = re.compile(r"\[S(\d+)\]")
MODE_TITLES = {"explain": "Explain", "debug": "Debug", "generate": "Generate"}


@dataclass
class TurnResult:
    conversation: Conversation
    user_message: Message
    assistant_message: Message
    language: str | None
    topic: str | None


def make_title(mode: str, text: str) -> str:
    first = next((ln.strip() for ln in text.splitlines() if ln.strip()
                  and not ln.strip().startswith("```")), "New conversation")
    first = re.sub(r"\s+", " ", first)
    if mode in MODE_TITLES:
        first = f"{MODE_TITLES[mode]}: {first}"
    return first if len(first) <= 60 else first[:57].rstrip() + "..."


def _history(db: Session, conv: Conversation) -> list[ChatTurn]:
    n = settings.CHAT_HISTORY_MESSAGES
    if n <= 0:
        return []
    msgs = db.scalars(select(Message).where(Message.conversation_id == conv.id)
                      .order_by(Message.id.desc()).limit(n)).all()
    turns = [ChatTurn(role=m.role, content=m.content) for m in reversed(msgs)]
    while turns and turns[0].role != "user":   # history must start with a user turn
        turns.pop(0)
    return turns


def _sources(chunks: list[RetrievedChunk], answer: str) -> list[dict] | None:
    if not chunks:
        return None
    cited = {int(n) for n in _CITATION.findall(answer)}
    out = []
    for i, c in enumerate(chunks, start=1):
        out.append({
            "label": f"S{i}", "source": c.source, "scope": c.scope, "page": c.page,
            "section": c.section, "subject": c.subject, "document_id": c.document_id,
            "score": c.score, "rerank_score": c.rerank_score,
            "snippet": c.text[:300], "cited": i in cited,
        })
    return out


def run_turn(
    db: Session,
    user: User,
    llm: LLMClient,
    *,
    mode: str,
    content: str,                    # what is stored + shown as the user's message
    retrieval_query: str | None = None,
    conversation_id: int | None = None,
    use_rag: bool = True,
    scope: str = "all",
    subject: str | None = None,
    document_ids: list[int] | None = None,
    language: str | None = None,
    topic: str | None = None,
) -> TurnResult:
    # 1. Conversation (ownership enforced -> 404 for other users' ids)
    conv = get_owned(db, user.id, conversation_id) if conversation_id else None

    # 2. Classify question for filtering + analytics
    detected_lang, detected_topic = classifier.classify(retrieval_query or content)
    language = language or detected_lang
    topic = topic or detected_topic

    # 3. Retrieve context (RAG). Retrieval problems degrade gracefully.
    chunks: list[RetrievedChunk] = []
    if use_rag:
        try:
            chunks = retrieve(
                retrieval_query or content, user.id, scope=scope, subject=subject,
                document_ids=document_ids,
                detected_subject=classifier.kb_subject(language, topic),
            )
        except Exception:
            logger.exception("Retrieval failed; answering without context")

    context = [ContextChunk(label=f"S{i}", source=c.source, page=c.page,
                            section=c.section, text=c.text)
               for i, c in enumerate(chunks, start=1)]

    # 4. Prompt = system rules + history + (context + question)
    system = build_system_prompt(mode, language, has_context=bool(context))
    turns = (_history(db, conv) if conv else []) + [
        ChatTurn(role="user", content=build_user_prompt(content, context))
    ]

    # 5. Generate (raises AppError on provider failure -> nothing is saved)
    result = llm.generate(system, turns)

    # 6. Persist both messages atomically
    if conv is None:
        # Title from the raw input (code / requirement), not the prompt wrapper
        conv = Conversation(user_id=user.id, title=make_title(mode, retrieval_query or content))
        db.add(conv)
        db.flush()
    user_msg = Message(conversation_id=conv.id, user_id=user.id, role="user",
                       content=content, mode=mode, language=language, topic=topic)
    bot_msg = Message(conversation_id=conv.id, user_id=user.id, role="assistant",
                      content=result.text, mode=mode, language=language, topic=topic,
                      sources=_sources(chunks, result.text), model=result.model,
                      latency_ms=result.latency_ms)
    db.add_all([user_msg, bot_msg])
    conv.updated_at = func.now(6)
    db.commit()
    for obj in (conv, user_msg, bot_msg):
        db.refresh(obj)
    return TurnResult(conv, user_msg, bot_msg, language, topic)
