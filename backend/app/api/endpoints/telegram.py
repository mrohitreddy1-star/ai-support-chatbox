from fastapi import APIRouter, Request, BackgroundTasks
from app.services.platforms.telegram_bot import telegram_bot_service

router = APIRouter()

@router.post("/webhook")
async def telegram_webhook(request: Request, background_tasks: BackgroundTasks):
    """
    Webhook endpoint for Telegram.
    We process the update in the background to return a fast 200 OK to Telegram.
    """
    update = await request.json()
    background_tasks.add_task(telegram_bot_service.process_update, update)
    return {"status": "ok"}
