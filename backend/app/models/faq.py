from sqlalchemy import Column, Integer, String, Text, DateTime, Boolean
from sqlalchemy.sql import func
from app.core.database import Base


class FAQ(Base):
    __tablename__ = "faq_data"

    id = Column(Integer, primary_key=True, index=True)
    question = Column(Text, index=True, nullable=False)
    answer = Column(Text, nullable=False)
    category = Column(String, index=True, nullable=False)
    keywords = Column(Text, nullable=True)
    is_demo = Column(Boolean, default=True)
    created_at = Column(DateTime(timezone=True), server_default=func.now())
    updated_at = Column(DateTime(timezone=True), onupdate=func.now())


class Intent(Base):
    __tablename__ = "intents"

    id = Column(Integer, primary_key=True, index=True)
    name = Column(String, unique=True, index=True, nullable=False)
    description = Column(Text, nullable=True)
    action_type = Column(String, nullable=False)  # 'faq', 'escalate', 'greeting', 'fallback'
