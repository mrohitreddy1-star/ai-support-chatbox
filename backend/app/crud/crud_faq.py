from typing import List, Optional
from sqlalchemy.orm import Session
from app.models.faq import FAQ
from app.schemas.faq import FAQCreate, FAQUpdate


def get_faq(db: Session, faq_id: int) -> Optional[FAQ]:
    return db.query(FAQ).filter(FAQ.id == faq_id).first()


def get_faqs(
    db: Session,
    skip: int = 0,
    limit: int = 100,
    category: Optional[str] = None,
    search: Optional[str] = None,
) -> List[FAQ]:
    query = db.query(FAQ)
    if category and category.lower() != "all":
        query = query.filter(FAQ.category.ilike(category))
    if search:
        pattern = f"%{search.strip()}%"
        query = query.filter(
            (FAQ.question.ilike(pattern))
            | (FAQ.answer.ilike(pattern))
            | (FAQ.keywords.ilike(pattern))
        )
    return query.order_by(FAQ.id.asc()).offset(skip).limit(limit).all()


def create_faq(db: Session, faq: FAQCreate) -> FAQ:
    db_faq = FAQ(**faq.model_dump())
    db.add(db_faq)
    db.commit()
    db.refresh(db_faq)
    return db_faq


def update_faq(db: Session, faq_id: int, faq_in: FAQUpdate) -> Optional[FAQ]:
    db_faq = get_faq(db, faq_id)
    if not db_faq:
        return None
    update_data = faq_in.model_dump(exclude_unset=True)
    for field, value in update_data.items():
        setattr(db_faq, field, value)
    db.commit()
    db.refresh(db_faq)
    return db_faq


def delete_faq(db: Session, faq_id: int) -> bool:
    db_faq = get_faq(db, faq_id)
    if not db_faq:
        return False
    db.delete(db_faq)
    db.commit()
    return True
