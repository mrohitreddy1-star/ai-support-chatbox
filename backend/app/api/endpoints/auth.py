from fastapi import APIRouter, Depends, HTTPException, status
from fastapi.security import OAuth2PasswordRequestForm
from sqlalchemy.orm import Session
from app.core.database import get_db
from app.core.security import verify_password, create_access_token, get_password_hash
from app.crud import crud_user
from app.schemas.user import UserCreate, User
from app.schemas.token import Token

router = APIRouter()

@router.post("/login/access-token", response_model=Token)
def login_access_token(db: Session = Depends(get_db), form_data: OAuth2PasswordRequestForm = Depends()):
    # We are simulating authentication with platform_id
    user = crud_user.get_user_by_platform_id(db, platform_id=form_data.username)
    if not user:
        # Auto-create user for seamless chat experience
        user = crud_user.create_user(db, UserCreate(platform_id=form_data.username, platform="web"))
    
    access_token = create_access_token(subject=user.id)
    return {"access_token": access_token, "token_type": "bearer"}
