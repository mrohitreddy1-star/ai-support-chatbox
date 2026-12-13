from typing import List, Optional
from fastapi import APIRouter, Depends, HTTPException, Request, status
from sqlalchemy.orm import Session
from app.ai.chain import process_chat_message
from app.core.config import settings
from app.core.database import get_db
from app.core.logging_config import logger
from app.crud import crud_chat, crud_user
from app.db.redis import redis_manager
from app.models.chat import Message as MessageModel
from app.schemas.chat import (
    ChatRequest,
    ChatResponse,
    ChatSessionCreate,
    ChatSessionSummary,
    FeedbackCreate,
    FeedbackOut,
    Message as MessageSchema,
    MessageCreate,
)
from app.schemas.user import UserCreate

router = APIRouter()


def _format_db_history(messages: List[MessageModel], limit: int = 6) -> str:
    recent = messages[-limit:]
    lines = []
    for m in recent:
        role = "User" if m.sender_type == "user" else "Bot"
        lines.append(f"{role}: {m.content}")
    return "\n".join(lines)


@router.post("/webhook", response_model=ChatResponse)
def receive_message(
    chat_req: ChatRequest,
    request: Request,
    db: Session = Depends(get_db),
):
    """Process an incoming chat message and return an AI, FAQ, or Fallback response."""
    client_ip = request.client.host if request.client else "unknown"
    rate_key = f"{chat_req.platform_id}:{client_ip}"
    if not redis_manager.check_rate_limit(rate_key, settings.RATE_LIMIT_PER_MINUTE):
        raise HTTPException(
            status_code=status.HTTP_429_TOO_MANY_REQUESTS,
            detail="Rate limit exceeded. Please wait a moment before sending more messages.",
        )

    # 1. Get or create user
    user = crud_user.get_user_by_platform_id(db, platform_id=chat_req.platform_id)
    if not user:
        user = crud_user.create_user(
            db,
            UserCreate(
                platform_id=chat_req.platform_id,
                platform=chat_req.platform,
                name=chat_req.platform_id,
            ),
        )

    # 2. Get specified session or active session
    session = None
    if chat_req.session_id is not None:
        session = crud_chat.get_session(db, session_id=chat_req.session_id)
        if not session:
            raise HTTPException(
                status_code=status.HTTP_404_NOT_FOUND,
                detail=f"Chat session {chat_req.session_id} not found.",
            )
    else:
        session = crud_chat.get_active_session_by_user(
            db, user_id=user.id, platform=chat_req.platform
        )

    if not session:
        title = chat_req.message[:48] + ("..." if len(chat_req.message) > 48 else "")
        session = crud_chat.create_session(
            db,
            ChatSessionCreate(
                user_id=user.id,
                platform=chat_req.platform,
                title=title,
            ),
        )
    elif session.title in ("Support Conversation", None, "") or len(session.messages) == 0:
        session.title = chat_req.message[:48] + ("..." if len(chat_req.message) > 48 else "")
        db.commit()

    # 3. Fetch conversation context (Redis first, DB fallback)
    session_key = f"session:{session.id}"
    chat_history = redis_manager.get_chat_history(session_key, limit=6)
    if not chat_history:
        existing_msgs = crud_chat.get_messages(db, session_id=session.id, limit=20)
        chat_history = _format_db_history(existing_msgs, limit=6)

    # 4. Store User Message
    user_msg = crud_chat.create_message(
        db,
        MessageCreate(
            session_id=session.id,
            sender_type="user",
            content=chat_req.message,
            response_source="user",
        ),
    )
    redis_manager.add_message(session_key, "User", chat_req.message)

    # 5. Run AI / FAQ / Fallback pipeline
    try:
        ai_result = process_chat_message(
            db=db,
            user_message=chat_req.message,
            session_id=session.id,
            chat_history=chat_history,
        )
    except Exception as exc:
        logger.exception("Unhandled error inside chat pipeline: %s", exc)
        ai_result = {
            "response": "I encountered an unexpected internal error while processing your request. Please try again.",
            "response_source": "fallback",
            "intent": "ERROR",
            "confidence": 0.0,
            "sentiment_score": 0.0,
            "matched_faq_id": None,
            "matched_faq_question": None,
            "suggested_questions": [],
        }

    # 6. Store Bot Response
    bot_msg = crud_chat.create_message(
        db,
        MessageCreate(
            session_id=session.id,
            sender_type="bot",
            content=ai_result["response"],
            response_source=ai_result["response_source"],
            intent_detected=ai_result["intent"],
            confidence=ai_result["confidence"],
            matched_faq_id=ai_result["matched_faq_id"],
            sentiment_score=ai_result["sentiment_score"],
        ),
    )
    redis_manager.add_message(session_key, "Bot", ai_result["response"])

    return ChatResponse(
        session_id=session.id,
        user_message=MessageSchema.model_validate(user_msg),
        bot_message=MessageSchema.model_validate(bot_msg),
        response_source=ai_result["response_source"],
        intent_detected=ai_result["intent"],
        confidence=ai_result["confidence"],
        matched_faq_question=ai_result["matched_faq_question"],
        suggested_questions=ai_result["suggested_questions"],
        sources=ai_result.get("sources", []),
    )


@router.get("/sessions", response_model=List[ChatSessionSummary])
def list_sessions(
    platform_id: Optional[str] = None,
    limit: int = 20,
    db: Session = Depends(get_db),
):
    if platform_id:
        user = crud_user.get_user_by_platform_id(db, platform_id=platform_id)
        if not user:
            return []
        sessions = crud_chat.get_sessions_by_user(db, user_id=user.id, limit=limit)
    else:
        sessions = crud_chat.get_recent_sessions(db, limit=limit)

    summaries: List[ChatSessionSummary] = []
    for s in sessions:
        msgs = crud_chat.get_messages(db, session_id=s.id, limit=200)
        summaries.append(
            ChatSessionSummary(
                id=s.id,
                user_id=s.user_id,
                platform=s.platform,
                title=s.title,
                status=s.status,
                created_at=s.created_at,
                updated_at=s.updated_at,
                message_count=len(msgs),
                last_message=msgs[-1].content[:100] if msgs else None,
            )
        )
    return summaries


@router.post("/sessions", response_model=ChatSessionSummary)
def create_new_session(
    platform_id: str = "web-guest",
    platform: str = "web",
    title: str = "New Support Conversation",
    db: Session = Depends(get_db),
):
    user = crud_user.get_user_by_platform_id(db, platform_id=platform_id)
    if not user:
        user = crud_user.create_user(
            db, UserCreate(platform_id=platform_id, platform=platform, name=platform_id)
        )
    session = crud_chat.create_session(
        db, ChatSessionCreate(user_id=user.id, platform=platform, title=title)
    )
    return ChatSessionSummary(
        id=session.id,
        user_id=session.user_id,
        platform=session.platform,
        title=session.title,
        status=session.status,
        created_at=session.created_at,
        updated_at=session.updated_at,
        message_count=0,
        last_message=None,
    )


@router.get("/sessions/{session_id}/messages", response_model=List[MessageSchema])
def get_session_messages(
    session_id: int,
    skip: int = 0,
    limit: int = 100,
    db: Session = Depends(get_db),
):
    session = crud_chat.get_session(db, session_id=session_id)
    if not session:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail=f"Chat session {session_id} not found.",
        )
    return crud_chat.get_messages(db, session_id=session_id, skip=skip, limit=limit)


@router.delete("/sessions/{session_id}/messages")
def clear_session_messages(session_id: int, db: Session = Depends(get_db)):
    cleared = crud_chat.clear_session_messages(db, session_id=session_id)
    if not cleared:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail=f"Chat session {session_id} not found.",
        )
    redis_manager.clear_history(f"session:{session_id}")
    return {"status": "cleared", "session_id": session_id}


@router.delete("/sessions/{session_id}")
def delete_chat_session(session_id: int, db: Session = Depends(get_db)):
    deleted = crud_chat.delete_session(db, session_id=session_id)
    if not deleted:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail=f"Chat session {session_id} not found.",
        )
    redis_manager.clear_history(f"session:{session_id}")
    return {"status": "deleted", "session_id": session_id}


@router.post("/feedback", response_model=FeedbackOut)
def submit_feedback(feedback_in: FeedbackCreate, db: Session = Depends(get_db)):
    session = crud_chat.get_session(db, session_id=feedback_in.session_id)
    if not session:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail=f"Chat session {feedback_in.session_id} not found.",
        )
    return crud_chat.create_feedback(db, feedback_in)
