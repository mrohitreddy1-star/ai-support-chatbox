from typing import Any, Dict, Optional, List
from pydantic import BaseModel, Field, field_validator
from datetime import datetime


class MessageBase(BaseModel):
    sender_type: str
    content: str


class MessageCreate(MessageBase):
    session_id: int
    response_source: Optional[str] = None
    intent_detected: Optional[str] = None
    confidence: Optional[float] = None
    matched_faq_id: Optional[int] = None
    sentiment_score: Optional[float] = None


class Message(MessageBase):
    id: int
    session_id: int
    response_source: Optional[str] = None
    intent_detected: Optional[str] = None
    confidence: Optional[float] = None
    matched_faq_id: Optional[int] = None
    sentiment_score: Optional[float] = None
    created_at: datetime

    model_config = {"from_attributes": True}


class ChatSessionBase(BaseModel):
    platform: str = "web"
    title: Optional[str] = "Support Conversation"
    status: Optional[str] = "active"


class ChatSessionCreate(ChatSessionBase):
    user_id: int


class ChatSessionSummary(ChatSessionBase):
    id: int
    user_id: int
    created_at: datetime
    updated_at: Optional[datetime] = None
    message_count: int = 0
    last_message: Optional[str] = None

    model_config = {"from_attributes": True}


class ChatSession(ChatSessionBase):
    id: int
    user_id: int
    created_at: datetime
    updated_at: Optional[datetime] = None
    messages: List[Message] = []

    model_config = {"from_attributes": True}


class ChatRequest(BaseModel):
    platform_id: str = Field(default="web-guest", min_length=1, max_length=128)
    platform: str = Field(default="web", min_length=1, max_length=32)
    message: str = Field(..., min_length=1, max_length=2000)
    session_id: Optional[int] = None
    user_id: Optional[int] = None

    @field_validator("message")
    @classmethod
    def validate_non_empty_message(cls, value: str) -> str:
        cleaned = value.strip()
        if not cleaned:
            raise ValueError("Message cannot be empty or whitespace only.")
        return cleaned


class ChatResponse(BaseModel):
    session_id: int
    user_message: Message
    bot_message: Message
    response_source: str  # 'ai', 'faq', 'fallback'
    intent_detected: str
    confidence: float
    matched_faq_question: Optional[str] = None
    suggested_questions: List[str] = []
    sources: List[Dict[str, Any]] = []


class FeedbackCreate(BaseModel):
    session_id: int
    message_id: Optional[int] = None
    rating: int = Field(..., ge=1, le=5)
    comments: Optional[str] = Field(default=None, max_length=1000)


class FeedbackOut(FeedbackCreate):
    id: int
    created_at: datetime

    model_config = {"from_attributes": True}
