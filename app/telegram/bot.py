import logging
import httpx
from app.config.settings import settings

logger = logging.getLogger(__name__)

class TelegramBot:
    def __init__(self):
        self.token = settings.TELEGRAM_BOT_TOKEN
        self.chat_id = settings.TELEGRAM_CHAT_ID
        self.enabled = settings.TELEGRAM_ALERTS_ENABLED
        self.base_url = f"https://api.telegram.org/bot{self.token}"
        self.last_update_id = 0

    async def get_updates(self, timeout: int = 30):
        if not self.enabled or not self.token:
            return []
            
        url = f"{self.base_url}/getUpdates"
        params = {"offset": self.last_update_id + 1, "timeout": timeout}
        
        async with httpx.AsyncClient() as client:
            try:
                response = await client.get(url, params=params, timeout=timeout + 5)
                response.raise_for_status()
                data = response.json()
                if data.get("ok"):
                    return data.get("result", [])
                return []
            except Exception as e:
                logger.error(f"Failed to fetch Telegram updates: {e}")
                return []

    async def start_polling(self, message_handler_callback):
        """Run continuously in the background, listening for Telegram messages."""
        if not self.enabled or not self.token:
            logger.info("Telegram polling disabled or missing token.")
            return

        logger.info("Started Telegram polling for incoming messages...")
        import asyncio
        while True:
            updates = await self.get_updates(timeout=30)
            for update in updates:
                self.last_update_id = update["update_id"]
                message = update.get("message")
                if message and "text" in message:
                    chat_id = message["chat"]["id"]
                    text = message["text"]
                    
                    # Only respond to authorized chat ID
                    if str(chat_id) == str(self.chat_id):
                        logger.info(f"Received message from user: {text}")
                        # Run the handler concurrently so we don't block polling
                        asyncio.create_task(message_handler_callback(text))
            
            await asyncio.sleep(1)

    async def send_message(self, text: str):
        if not self.enabled or not self.token or not self.chat_id:
            logger.info(f"Telegram disabled. Would have sent: {text}")
            return
            
        url = f"{self.base_url}/sendMessage"
        payload = {
            "chat_id": self.chat_id,
            "text": text
        }
        
        async with httpx.AsyncClient() as client:
            try:
                response = await client.post(url, json=payload, timeout=10.0)
                response.raise_for_status()
            except httpx.RequestError as e:
                logger.error(f"Failed to send Telegram message: {e}")

    async def send_alert(self, title: str, details: str):
        """Send critical alerts immediately."""
        text = f"🚨 *{title}* 🚨\n\n{details}"
        # Telegram MarkdownV2 requires escaping certain characters, simplified here
        text = text.replace(".", "\.").replace("-", "\-").replace("!", "\!")
        await self.send_message(text)

    async def send_daily_report(self, state: dict):
        """Send the scheduled daily digest."""
        text = (
            f"📊 *Daily Report*\n"
            f"Capital: ${state.get('capital')}\n"
            f"Mode: {state.get('mode')}\n"
            f"Health: {state.get('health_state')}\n"
            f"Reasoning: {state.get('reasoning', 'No trades taken due to $5 capital minimum notional limits.')}\n"
        )
        text = text.replace(".", "\.").replace("-", "\-")
        await self.send_message(text)
