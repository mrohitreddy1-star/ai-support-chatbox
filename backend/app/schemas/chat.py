from typing import Optional, List
from pydantic import BaseModel
from datetime import datetime

class MessageBase(BaseModel):
    sender_type: str
    content: str

class MessageCreate(MessageBase):
    session_id: int

class Message(MessageBase):
    id: int
    session_id: int
    intent_detected: Optional[str] = None
    sentiment_score: Optional[float] = None
    created_at: datetime

    class Config:
        from_attributes = True

class ChatSessionBase(BaseModel):
    platform: str
    status: Optional[str] = "active"

class ChatSessionCreate(ChatSessionBase):
    user_id: int

class ChatSession(ChatSessionBase):
    id: int
    user_id: int
    created_at: datetime
    updated_at: Optional[datetime] = None
    messages: List[Message] = []

    class Config:
        from_attributes = True

class ChatRequest(BaseModel):
    user_id: int
    platform: str
    platform_id: str
    message: str
