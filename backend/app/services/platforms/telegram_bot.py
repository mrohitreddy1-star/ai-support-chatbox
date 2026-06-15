import httpx
from app.core.config import settings
from app.services.ai.langchain_service import ai_service
from app.db.redis import redis_manager

class TelegramBotService:
    def __init__(self):
        self.bot_token = settings.TELEGRAM_BOT_TOKEN
        self.api_url = f"https://api.telegram.org/bot{self.bot_token}"

    async def send_message(self, chat_id: int, text: str):
        if not self.bot_token:
            print("Warning: Telegram bot token not set. Message not sent.")
            return

        async with httpx.AsyncClient() as client:
            payload = {
                "chat_id": chat_id,
                "text": text,
                "parse_mode": "Markdown"
            }
            response = await client.post(f"{self.api_url}/sendMessage", json=payload)
            response.raise_for_status()

    async def process_update(self, update: dict):
        """Process incoming webhook update from Telegram"""
        if "message" not in update:
            return # Ignore non-message updates for now
            
        message = update["message"]
        chat_id = message["chat"]["id"]
        platform_id = f"telegram_{chat_id}"
        
        if "text" not in message:
            # Handle non-text messages (voice, etc.) later
            await self.send_message(chat_id, "Sorry, I can only process text messages right now.")
            return

        user_text = message["text"]

        # 1. Get chat history from Redis
        chat_history = redis_manager.get_chat_history(platform_id=platform_id, limit=6)

        # 2. Add user message to Redis memory
        redis_manager.add_message(platform_id=platform_id, role="User", content=user_text)

        # 3. Process query via AI pipeline
        ai_response_data = ai_service.process_query(user_query=user_text, chat_history=chat_history)
        bot_reply = ai_response_data["response"]

        # 4. Add bot response to Redis memory
        redis_manager.add_message(platform_id=platform_id, role="Bot", content=bot_reply)

        # 5. Send message back to Telegram
        await self.send_message(chat_id, bot_reply)
        
        # (Optional) Here we would also asynchronously save this to PostgreSQL for permanent logging

telegram_bot_service = TelegramBotService()
