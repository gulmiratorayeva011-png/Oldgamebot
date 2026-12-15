"""Xabar animatsiyalari (shaxsiy chatda). Telegram rad etsa, xabar animatsiyasiz yuboriladi."""
from aiogram.exceptions import TelegramBadRequest

IDS = {"party": "5046509860389126442", "fire": "5104841245755180586"}


async def send(bot, chat_id, text: str, effect: str | None = None, **kwargs):
    if effect in IDS and isinstance(chat_id, int) and chat_id > 0:
        try:
            return await bot.send_message(chat_id, text, message_effect_id=IDS[effect], **kwargs)
        except TelegramBadRequest:
            pass
    return await bot.send_message(chat_id, text, **kwargs)
