from fastapi import APIRouter, Depends, HTTPException
from sqlalchemy.orm import Session
from typing import List
from app.api import deps
from app.models.faq import FAQ
from app.schemas.faq import FAQ as FAQSchema, FAQCreate, FAQUpdate
from app.models.user import Admin
from app.services.ai.vector_store import vector_store
import uuid

router = APIRouter()

@router.get("/", response_model=List[FAQSchema])
def read_faqs(
    db: Session = Depends(deps.get_db),
    skip: int = 0,
    limit: int = 100,
    current_admin: Admin = Depends(deps.get_current_admin)
):
    faqs = db.query(FAQ).offset(skip).limit(limit).all()
    return faqs

@router.post("/", response_model=FAQSchema)
def create_faq(
    *,
    db: Session = Depends(deps.get_db),
    faq_in: FAQCreate,
    current_admin: Admin = Depends(deps.get_current_admin)
):
    # Create UUID for embedding
    embedding_id = str(uuid.uuid4())
    
    # Store in Postgres
    db_faq = FAQ(
        question=faq_in.question,
        answer=faq_in.answer,
        category=faq_in.category,
        embedding_id=embedding_id
    )
    db.add(db_faq)
    db.commit()
    db.refresh(db_faq)
    
    # Store in ChromaDB
    doc_text = f"Q: {faq_in.question}\nA: {faq_in.answer}"
    vector_store.add_faqs(
        documents=[doc_text],
        metadatas=[{"faq_id": db_faq.id, "category": faq_in.category or "general"}],
        ids=[embedding_id]
    )
    
    return db_faq
