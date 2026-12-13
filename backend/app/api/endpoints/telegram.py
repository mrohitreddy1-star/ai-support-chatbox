from typing import Any, Dict
from fastapi import APIRouter
from app.services.platforms.telegram_bot import telegram_bot_service

router = APIRouter()


@router.post("/webhook")
async def telegram_webhook(update: Dict[str, Any]):
    """
    Webhook endpoint for Telegram updates.
    Processes the message through the unified AI + FAQ pipeline and returns the result.
    """
    result = await telegram_bot_service.process_update(update, send_outbound=True)
    return result
