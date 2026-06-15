from typing import Optional
from pydantic import BaseModel
from datetime import datetime

class UserBase(BaseModel):
    platform_id: str
    platform: str
    name: Optional[str] = None
    is_active: Optional[bool] = True
    is_admin: Optional[bool] = False

class UserCreate(UserBase):
    pass

class User(UserBase):
    id: int
    created_at: datetime
    updated_at: Optional[datetime] = None

    class Config:
        from_attributes = True
