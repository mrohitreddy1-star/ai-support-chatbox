from typing import Optional
from sqlalchemy.orm import Session
from app.models.user import User
from app.schemas.user import UserCreate
from app.core.security import get_password_hash


def get_user(db: Session, user_id: int) -> Optional[User]:
    return db.query(User).filter(User.id == user_id).first()


def get_user_by_platform_id(db: Session, platform_id: str) -> Optional[User]:
    return db.query(User).filter(User.platform_id == platform_id).first()


def create_user(db: Session, user: UserCreate) -> User:
    password_hash = get_password_hash(user.password) if user.password else None
    db_user = User(
        platform_id=user.platform_id,
        platform=user.platform,
        name=user.name,
        email=user.email,
        password_hash=password_hash,
        is_active=user.is_active if user.is_active is not None else True,
        is_admin=bool(user.is_admin),
    )
    db.add(db_user)
    db.commit()
    db.refresh(db_user)
    return db_user
