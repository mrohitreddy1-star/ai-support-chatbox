from fastapi import APIRouter, Depends, HTTPException, status
from fastapi.security import OAuth2PasswordRequestForm
from sqlalchemy.orm import Session
from app.api.deps import get_current_user
from app.core.database import get_db
from app.core.security import create_access_token, verify_password
from app.crud import crud_user
from app.models.user import User as UserModel
from app.schemas.token import Token
from app.schemas.user import AdminLoginRequest, User, UserCreate

router = APIRouter()


@router.post("/login/access-token", response_model=Token)
def login_access_token(
    db: Session = Depends(get_db),
    form_data: OAuth2PasswordRequestForm = Depends(),
):
    user = crud_user.get_user_by_platform_id(db, platform_id=form_data.username)
    if user and user.password_hash:
        if not verify_password(form_data.password, user.password_hash):
            raise HTTPException(
                status_code=status.HTTP_401_UNAUTHORIZED,
                detail="Incorrect username or password.",
            )
    elif not user:
        user = crud_user.create_user(
            db,
            UserCreate(
                platform_id=form_data.username,
                platform="web",
                name=form_data.username,
            ),
        )

    access_token = create_access_token(subject=user.id)
    return {"access_token": access_token, "token_type": "bearer"}


@router.post("/admin-login")
def admin_login(payload: AdminLoginRequest, db: Session = Depends(get_db)):
    user = crud_user.get_user_by_platform_id(db, platform_id=payload.username)
    if (
        not user
        or not user.is_admin
        or not user.password_hash
        or not verify_password(payload.password, user.password_hash)
    ):
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="Invalid admin credentials.",
        )

    access_token = create_access_token(subject=user.id)
    return {
        "access_token": access_token,
        "token_type": "bearer",
        "user": User.model_validate(user),
    }


@router.get("/me", response_model=User)
def read_current_user(current_user: UserModel = Depends(get_current_user)):
    return current_user
