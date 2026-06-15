from sqlalchemy import Column, Integer, String, Boolean, DateTime
from sqlalchemy.sql import func
from app.core.database import Base

class User(Base):
    __tablename__ = "users"

    id = Column(Integer, primary_key=True, index=True)
    platform_id = Column(String, unique=True, index=True) # E.g., WhatsApp number, Telegram ID
    platform = Column(String) # 'whatsapp', 'telegram', 'web', 'instagram', 'messenger'
    name = Column(String, nullable=True)
    is_active = Column(Boolean, default=True)
    is_admin = Column(Boolean, default=False) # Handles admins table requirement
    created_at = Column(DateTime(timezone=True), server_default=func.now())
    updated_at = Column(DateTime(timezone=True), onupdate=func.now())
