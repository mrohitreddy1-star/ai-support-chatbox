from fastapi import APIRouter
from app.api.endpoints import telegram, auth, faqs

api_router = APIRouter()
api_router.include_router(telegram.router, prefix="/telegram", tags=["telegram"])
api_router.include_router(auth.router, prefix="/auth", tags=["auth"])
api_router.include_router(faqs.router, prefix="/faqs", tags=["faqs"])
