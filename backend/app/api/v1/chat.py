from fastapi import APIRouter, Depends
from sqlalchemy.orm import Session

from app.ai.llm import LLMClient, get_llm
from app.api.deps import get_current_user
from app.db.session import get_db
from app.models import User
from app.schemas.chat import ChatRequest, ChatResponse, MessageOut
from app.schemas.common import ErrorResponse
from app.services import chat_service, document_service

router = APIRouter(tags=["chat"])

AI_ERRORS = {
    404: {"model": ErrorResponse, "description": "Conversation / document not found"},
    429: {"model": ErrorResponse, "description": "AI rate limit"},
    502: {"model": ErrorResponse, "description": "AI provider error"},
    503: {"model": ErrorResponse, "description": "AI not configured"},
    504: {"model": ErrorResponse, "description": "AI timeout"},
}


def to_response(r: chat_service.TurnResult) -> ChatResponse:
    return ChatResponse(
        conversation_id=r.conversation.id,
        conversation_title=r.conversation.title,
        user_message=MessageOut.model_validate(r.user_message),
        assistant_message=MessageOut.model_validate(r.assistant_message),
        detected_language=r.language,
        detected_topic=r.topic,
    )


@router.post("/chat", response_model=ChatResponse, responses=AI_ERRORS)
def chat(
    data: ChatRequest,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
    llm: LLMClient = Depends(get_llm),
):
    """Ask a technical question.

    - Omit `conversation_id` to start a new conversation; pass it to continue one
      (the last messages are sent to the model as context).
    - `use_rag` retrieves passages from the built-in knowledge base and/or your
      uploaded documents (`scope`), optionally restricted by `subject` or `document_ids`.
    """
    document_service.validate_document_ids(db, current_user.id, data.document_ids)
    scope = "documents" if data.document_ids else data.scope
    result = chat_service.run_turn(
        db, current_user, llm, mode="chat", content=data.message,
        conversation_id=data.conversation_id, use_rag=data.use_rag, scope=scope,
        subject=data.subject, document_ids=data.document_ids,
    )
    return to_response(result)
