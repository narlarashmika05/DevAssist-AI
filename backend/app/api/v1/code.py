"""Code tools (Modules 9-11). Each call is a turn in a conversation, so results
appear in history and analytics. RAG is off: the code itself is the context."""
from fastapi import APIRouter, Depends
from sqlalchemy.orm import Session

from app.ai import classifier
from app.ai.llm import LLMClient, get_llm
from app.ai.prompts import build_code_request
from app.api.deps import get_current_user
from app.api.v1.chat import AI_ERRORS, to_response
from app.db.session import get_db
from app.models import User
from app.schemas.chat import ChatResponse
from app.schemas.code import DebugRequest, ExplainRequest, GenerateRequest
from app.services import chat_service

router = APIRouter(prefix="/code", tags=["code tools"])


@router.post("/explain", response_model=ChatResponse, responses=AI_ERRORS)
def explain_code(data: ExplainRequest, current_user: User = Depends(get_current_user),
                 db: Session = Depends(get_db), llm: LLMClient = Depends(get_llm)):
    """Line-by-line explanation, functions/classes, algorithm, complexity."""
    language = data.language or classifier.detect_language(data.code)
    content = build_code_request("explain", code=data.code, language=language)
    result = chat_service.run_turn(
        db, current_user, llm, mode="explain", content=content,
        retrieval_query=data.code, conversation_id=data.conversation_id,
        use_rag=False, language=language)
    return to_response(result)


@router.post("/debug", response_model=ChatResponse, responses=AI_ERRORS)
def debug_code(data: DebugRequest, current_user: User = Depends(get_current_user),
               db: Session = Depends(get_db), llm: LLMClient = Depends(get_llm)):
    """Root cause, explanation, fix, corrected code and what changed."""
    language = data.language or classifier.detect_language(
        data.code + "\n" + (data.error_message or ""))
    content = build_code_request("debug", code=data.code, language=language,
                                 error_message=data.error_message or "",
                                 expected=data.expected_behavior or "")
    result = chat_service.run_turn(
        db, current_user, llm, mode="debug", content=content,
        retrieval_query=data.code, conversation_id=data.conversation_id,
        use_rag=False, language=language)
    return to_response(result)


@router.post("/generate", response_model=ChatResponse, responses=AI_ERRORS)
def generate_code(data: GenerateRequest, current_user: User = Depends(get_current_user),
                  db: Session = Depends(get_db), llm: LLMClient = Depends(get_llm)):
    """Code from a natural-language requirement, with explanation, sample I/O,
    edge cases and complexity."""
    content = build_code_request("generate", requirement=data.requirement,
                                 language=data.language, extra=data.notes or "")
    result = chat_service.run_turn(
        db, current_user, llm, mode="generate", content=content,
        retrieval_query=data.requirement, conversation_id=data.conversation_id,
        use_rag=False, language=data.language)
    return to_response(result)
