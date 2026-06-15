from sqlalchemy.orm import Session
from app.models.chat import ChatSession, Message
from app.schemas.chat import ChatSessionCreate, MessageCreate

def get_session(db: Session, session_id: int):
    return db.query(ChatSession).filter(ChatSession.id == session_id).first()

def get_active_session_by_user(db: Session, user_id: int, platform: str):
    return db.query(ChatSession).filter(
        ChatSession.user_id == user_id,
        ChatSession.platform == platform,
        ChatSession.status == "active"
    ).first()

def create_session(db: Session, session: ChatSessionCreate):
    db_session = ChatSession(**session.model_dump())
    db.add(db_session)
    db.commit()
    db.refresh(db_session)
    return db_session

def get_messages(db: Session, session_id: int, skip: int = 0, limit: int = 50):
    return db.query(Message).filter(Message.session_id == session_id).order_by(Message.created_at.asc()).offset(skip).limit(limit).all()

def create_message(db: Session, message: MessageCreate, intent: str = None, sentiment: float = None):
    db_msg = Message(**message.model_dump(), intent_detected=intent, sentiment_score=sentiment)
    db.add(db_msg)
    db.commit()
    db.refresh(db_msg)
    return db_msg
