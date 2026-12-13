from fastapi import APIRouter
from app.api.endpoints import analytics, auth, chat, documents, faq, telegram

api_router = APIRouter()

api_router.include_router(auth.router, prefix="/auth", tags=["auth"])
api_router.include_router(chat.router, prefix="/chat", tags=["chat"])
api_router.include_router(faq.router, prefix="/faq", tags=["faq"])
api_router.include_router(documents.router, prefix="/documents", tags=["documents"])
api_router.include_router(analytics.router, prefix="/analytics", tags=["analytics"])
api_router.include_router(telegram.router, prefix="/telegram", tags=["telegram"])
