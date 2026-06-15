from fastapi import APIRouter, Depends, HTTPException
from sqlalchemy.orm import Session
from typing import List
from app.core.database import get_db
from app.crud import crud_faq
from app.schemas.faq import FAQCreate, FAQ

router = APIRouter()

@router.post("/", response_model=FAQ)
def create_faq_endpoint(faq: FAQCreate, db: Session = Depends(get_db)):
    return crud_faq.create_faq(db, faq)

@router.get("/", response_model=List[FAQ])
def read_faqs(skip: int = 0, limit: int = 100, db: Session = Depends(get_db)):
    return crud_faq.get_faqs(db, skip=skip, limit=limit)
