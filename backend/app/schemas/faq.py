from typing import Optional
from pydantic import BaseModel, Field
from datetime import datetime


class FAQBase(BaseModel):
    question: str = Field(..., min_length=3, max_length=500)
    answer: str = Field(..., min_length=3, max_length=4000)
    category: str = Field(..., min_length=2, max_length=100)
    keywords: Optional[str] = None
    is_demo: bool = True


class FAQCreate(FAQBase):
    pass


class FAQUpdate(BaseModel):
    question: Optional[str] = Field(default=None, min_length=3, max_length=500)
    answer: Optional[str] = Field(default=None, min_length=3, max_length=4000)
    category: Optional[str] = Field(default=None, min_length=2, max_length=100)
    keywords: Optional[str] = None


class FAQ(FAQBase):
    id: int
    created_at: datetime
    updated_at: Optional[datetime] = None

    model_config = {"from_attributes": True}
