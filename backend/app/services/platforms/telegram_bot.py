from typing import Any, Dict
import httpx
from app.ai.chain import process_chat_message
from app.core.config import settings
from app.core.database import SessionLocal
from app.core.logging_config import logger
from app.crud import crud_chat, crud_user
from app.db.redis import redis_manager
from app.schemas.chat import ChatSessionCreate, MessageCreate
from app.schemas.user import UserCreate


class TelegramBotService:
    def __init__(self) -> None:
        self.bot_token = settings.TELEGRAM_BOT_TOKEN

    @property
    def api_url(self) -> str:
        return f"https://api.telegram.org/bot{settings.TELEGRAM_BOT_TOKEN}"

    async def send_message(self, chat_id: int, text: str) -> bool:
        if not settings.TELEGRAM_BOT_TOKEN:
            logger.info("TELEGRAM_BOT_TOKEN not configured; skipping outbound Telegram API call.")
            return False

        async with httpx.AsyncClient(timeout=10.0) as client:
            payload = {
                "chat_id": chat_id,
                "text": text,
            }
            response = await client.post(f"{self.api_url}/sendMessage", json=payload)
            response.raise_for_status()
            return True

    async def process_update(self, update: Dict[str, Any], send_outbound: bool = True) -> Dict[str, Any]:
        """Process an incoming Telegram webhook update using the unified AI + FAQ pipeline."""
        message = update.get("message")
        if not message:
            return {"status": "ignored", "reason": "No message payload in update"}

        chat = message.get("chat", {})
        chat_id = chat.get("id")
        if chat_id is None:
            return {"status": "ignored", "reason": "Missing chat.id"}

        platform_id = f"telegram_{chat_id}"
        sender_info = message.get("from", {})
        display_name = " ".join(
            part for part in [sender_info.get("first_name"), sender_info.get("last_name")] if part
        ) or sender_info.get("username") or platform_id

        text = (message.get("text") or "").strip()
        if not text:
            reply = "Sorry, I currently support text messages on Telegram. Please type your question."
            if send_outbound:
                try:
                    await self.send_message(chat_id, reply)
                except Exception as exc:
                    logger.warning("Failed sending Telegram fallback message: %s", exc)
            return {"status": "ok", "reply": reply, "response_source": "fallback", "intent": "UNCLEAR"}

        # Handle /start command gracefully
        if text.startswith("/start"):
            text = "hello"

        db = SessionLocal()
        try:
            user = crud_user.get_user_by_platform_id(db, platform_id=platform_id)
            if not user:
                user = crud_user.create_user(
                    db,
                    UserCreate(platform_id=platform_id, platform="telegram", name=display_name),
                )

            session = crud_chat.get_active_session_by_user(db, user_id=user.id, platform="telegram")
            if not session:
                session = crud_chat.create_session(
                    db,
                    ChatSessionCreate(
                        user_id=user.id,
                        platform="telegram",
                        title=f"Telegram: {display_name}",
                    ),
                )

            session_id = session.id
            session_key = f"session:{session_id}"
            history = redis_manager.get_chat_history(session_key, limit=6)

            crud_chat.create_message(
                db,
                MessageCreate(
                    session_id=session_id,
                    sender_type="user",
                    content=text,
                    response_source="user",
                ),
            )
            redis_manager.add_message(session_key, "User", text)

            ai_result = process_chat_message(
                db=db,
                user_message=text,
                session_id=session_id,
                chat_history=history,
            )

            crud_chat.create_message(
                db,
                MessageCreate(
                    session_id=session_id,
                    sender_type="bot",
                    content=ai_result["response"],
                    response_source=ai_result["response_source"],
                    intent_detected=ai_result["intent"],
                    confidence=ai_result["confidence"],
                    matched_faq_id=ai_result["matched_faq_id"],
                    sentiment_score=ai_result["sentiment_score"],
                ),
            )
            redis_manager.add_message(session_key, "Bot", ai_result["response"])
        finally:
            db.close()

        sent_to_telegram = False
        if send_outbound:
            try:
                sent_to_telegram = await self.send_message(chat_id, ai_result["response"])
            except Exception as exc:
                logger.warning("Failed sending Telegram message to %s: %s", chat_id, exc)

        return {
            "status": "ok",
            "session_id": session_id,
            "reply": ai_result["response"],
            "response_source": ai_result["response_source"],
            "intent": ai_result["intent"],
            "sent_to_telegram": sent_to_telegram,
        }


telegram_bot_service = TelegramBotService()
