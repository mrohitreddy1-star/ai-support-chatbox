from fastapi import APIRouter, Depends, HTTPException
from sqlalchemy.orm import Session
from typing import List
from app.core.database import get_db
from app.crud import crud_chat, crud_user
from app.schemas.chat import ChatRequest, Message as MessageSchema, ChatSessionCreate, MessageCreate
from app.ai.chain import process_chat_message

router = APIRouter()

@router.post("/webhook", response_model=MessageSchema)
def receive_message(chat_req: ChatRequest, db: Session = Depends(get_db)):
    # 1. Get or Create User
    user = crud_user.get_user_by_platform_id(db, platform_id=chat_req.platform_id)
    if not user:
        from app.schemas.user import UserCreate
        user = crud_user.create_user(db, UserCreate(platform_id=chat_req.platform_id, platform=chat_req.platform))
    
    # 2. Get or Create Active Session
    session = crud_chat.get_active_session_by_user(db, user_id=user.id, platform=chat_req.platform)
    if not session:
        session = crud_chat.create_session(db, ChatSessionCreate(user_id=user.id, platform=chat_req.platform))
        
    # 3. Store User Message
    user_msg = crud_chat.create_message(
        db, 
        MessageCreate(session_id=session.id, sender_type="user", content=chat_req.message)
    )
    
    # 4. Call AI Module
    ai_response_text, detected_intent = process_chat_message(chat_req.message, session.id)
    
    # 5. Store AI Response
    bot_msg = crud_chat.create_message(
        db,
        MessageCreate(session_id=session.id, sender_type="bot", content=ai_response_text),
        intent=detected_intent
    )
    
    return bot_msg

@router.get("/sessions/{session_id}/messages", response_model=List[MessageSchema])
def get_session_messages(session_id: int, skip: int = 0, limit: int = 50, db: Session = Depends(get_db)):
    messages = crud_chat.get_messages(db, session_id=session_id, skip=skip, limit=limit)
    return messages
