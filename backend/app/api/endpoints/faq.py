from typing import List, Optional
from fastapi import APIRouter, Depends, HTTPException, Response, status
from sqlalchemy import func
from sqlalchemy.orm import Session
from app.ai.vector_store import vector_store
from app.api.deps import get_current_admin
from app.core.database import get_db
from app.core.logging_config import logger
from app.crud import crud_faq
from app.models.faq import FAQ as FAQModel
from app.models.user import User
from app.schemas.faq import FAQ, FAQCreate, FAQUpdate

router = APIRouter()


@router.get("/", response_model=List[FAQ])
def read_faqs(
    skip: int = 0,
    limit: int = 100,
    category: Optional[str] = None,
    search: Optional[str] = None,
    db: Session = Depends(get_db),
):
    return crud_faq.get_faqs(
        db, skip=skip, limit=limit, category=category, search=search
    )


@router.get("/categories")
def list_faq_categories(db: Session = Depends(get_db)):
    rows = (
        db.query(FAQModel.category, func.count(FAQModel.id))
        .group_by(FAQModel.category)
        .order_by(FAQModel.category.asc())
        .all()
    )
    return [{"category": cat, "count": count} for cat, count in rows]


def _sync_faq_vector_safe(operation: str, faq_id: int, fn, response: Response) -> None:
    """
    Execute a ChromaDB FAQ sync operation after the authoritative SQL commit.
    Logs failures with context and surfaces sync status via header without
    falsely reporting a SQL failure.
    """
    try:
        fn()
        response.headers["X-Vector-Sync-Status"] = "synced"
    except Exception as exc:
        logger.error(
            "ChromaDB sync failed after SQL commit (operation=%s, faq_id=%s): %s",
            operation,
            faq_id,
            exc,
        )
        response.headers["X-Vector-Sync-Status"] = "failed"


@router.post("/", response_model=FAQ, status_code=status.HTTP_201_CREATED)
def create_faq_endpoint(
    faq: FAQCreate,
    response: Response,
    db: Session = Depends(get_db),
    current_admin: User = Depends(get_current_admin),
):
    created = crud_faq.create_faq(db, faq)
    _sync_faq_vector_safe(
        "create",
        created.id,
        lambda: vector_store.sync_faqs([created]),
        response,
    )
    return created


@router.put("/{faq_id}", response_model=FAQ)
def update_faq_endpoint(
    faq_id: int,
    faq_in: FAQUpdate,
    response: Response,
    db: Session = Depends(get_db),
    current_admin: User = Depends(get_current_admin),
):
    updated = crud_faq.update_faq(db, faq_id=faq_id, faq_in=faq_in)
    if not updated:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail=f"FAQ {faq_id} not found.",
        )
    _sync_faq_vector_safe(
        "update",
        updated.id,
        lambda: vector_store.sync_faqs([updated]),
        response,
    )
    return updated


@router.delete("/{faq_id}")
def delete_faq_endpoint(
    faq_id: int,
    response: Response,
    db: Session = Depends(get_db),
    current_admin: User = Depends(get_current_admin),
):
    deleted = crud_faq.delete_faq(db, faq_id=faq_id)
    if not deleted:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail=f"FAQ {faq_id} not found.",
        )
    _sync_faq_vector_safe(
        "delete",
        faq_id,
        lambda: vector_store.delete_by_ids([f"faq_{faq_id}"]),
        response,
    )
    return {
        "status": "deleted",
        "faq_id": faq_id,
        "vector_sync": response.headers.get("X-Vector-Sync-Status", "synced"),
    }


@router.post("/reconcile")
def reconcile_faq_vectors(
    db: Session = Depends(get_db),
    current_admin: User = Depends(get_current_admin),
):
    """Reconcile ChromaDB FAQ vectors with the authoritative SQL FAQ table."""
    all_faqs = db.query(FAQModel).all()
    stats = vector_store.reconcile_faqs(all_faqs)
    return {"status": "reconciled", **stats}
