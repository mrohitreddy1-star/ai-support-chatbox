from typing import List, Optional
from sqlalchemy.orm import Session
from app.models.chat import ChatSession, Message, Feedback
from app.models.analytics import Escalation
from app.schemas.chat import ChatSessionCreate, MessageCreate, FeedbackCreate


def get_session(db: Session, session_id: int) -> Optional[ChatSession]:
    return db.query(ChatSession).filter(ChatSession.id == session_id).first()


def get_active_session_by_user(
    db: Session, user_id: int, platform: str
) -> Optional[ChatSession]:
    return (
        db.query(ChatSession)
        .filter(
            ChatSession.user_id == user_id,
            ChatSession.platform == platform,
            ChatSession.status == "active",
        )
        .order_by(ChatSession.id.desc())
        .first()
    )


def get_sessions_by_user(
    db: Session, user_id: int, limit: int = 20
) -> List[ChatSession]:
    return (
        db.query(ChatSession)
        .filter(ChatSession.user_id == user_id)
        .order_by(ChatSession.id.desc())
        .limit(limit)
        .all()
    )


def get_recent_sessions(db: Session, limit: int = 25) -> List[ChatSession]:
    return (
        db.query(ChatSession)
        .order_by(ChatSession.id.desc())
        .limit(limit)
        .all()
    )


def create_session(db: Session, session: ChatSessionCreate) -> ChatSession:
    db_session = ChatSession(**session.model_dump())
    db.add(db_session)
    db.commit()
    db.refresh(db_session)
    return db_session


def clear_session_messages(db: Session, session_id: int) -> bool:
    session = get_session(db, session_id)
    if not session:
        return False
    db.query(Feedback).filter(Feedback.session_id == session_id).delete()
    db.query(Message).filter(Message.session_id == session_id).delete()
    session.status = "active"
    db.commit()
    return True


def delete_session(db: Session, session_id: int) -> bool:
    session = get_session(db, session_id)
    if not session:
        return False
    db.query(Escalation).filter(Escalation.session_id == session_id).delete()
    db.delete(session)
    db.commit()
    return True


def get_messages(
    db: Session, session_id: int, skip: int = 0, limit: int = 100
) -> List[Message]:
    return (
        db.query(Message)
        .filter(Message.session_id == session_id)
        .order_by(Message.id.asc())
        .offset(skip)
        .limit(limit)
        .all()
    )


def create_message(db: Session, message: MessageCreate) -> Message:
    db_msg = Message(**message.model_dump())
    db.add(db_msg)
    db.commit()
    db.refresh(db_msg)
    return db_msg


def create_feedback(db: Session, feedback_in: FeedbackCreate) -> Feedback:
    db_feedback = Feedback(**feedback_in.model_dump())
    db.add(db_feedback)
    db.commit()
    db.refresh(db_feedback)
    return db_feedback


def create_escalation(db: Session, session_id: int, reason: str) -> Escalation:
    existing = (
        db.query(Escalation)
        .filter(Escalation.session_id == session_id, Escalation.status == "pending")
        .first()
    )
    if existing:
        return existing
    escalation = Escalation(session_id=session_id, reason=reason, status="pending")
    db.add(escalation)
    session = get_session(db, session_id)
    if session:
        session.status = "escalated"
    db.commit()
    db.refresh(escalation)
    return escalation
