from sqlalchemy.orm import Session
from app.models.faq import FAQ
from app.schemas.faq import FAQCreate

def get_faq(db: Session, faq_id: int):
    return db.query(FAQ).filter(FAQ.id == faq_id).first()

def get_faqs(db: Session, skip: int = 0, limit: int = 100):
    return db.query(FAQ).offset(skip).limit(limit).all()

def create_faq(db: Session, faq: FAQCreate):
    db_faq = FAQ(**faq.model_dump())
    db.add(db_faq)
    db.commit()
    db.refresh(db_faq)
    return db_faq
