"""Telegram Bot API bilan ishlash (obuna tekshirish, xabar va fayl yuborish)."""
import asyncio
import logging
import time

from aiogram import Bot
from aiogram.exceptions import TelegramAPIError, TelegramRetryAfter
from aiogram.types import (BotCommand, BotCommandScopeChat, BufferedInputFile, InlineKeyboardButton,
                           InlineKeyboardMarkup, MenuButtonWebApp, WebAppInfo)

from bot import effects, keyboards
from bot.flow import COMMAND_LIST
from services.i18n import tr

log = logging.getLogger("telegram")
MEMBER = {"member", "administrator", "creator"}


class Telegram:
    def __init__(self, bot: Bot):
        self.bot = bot
        self.bot_username = ""
        self.webapp_url = ""
        self._cache: dict[tuple, float] = {}

    async def is_member(self, chat_id: str, user_id: int) -> bool:
        if self._cache.get((chat_id, user_id), 0) > time.monotonic():
            return True
        try:
            member = await self.bot.get_chat_member(chat_id, user_id)
        except TelegramAPIError as exc:
            log.warning("Obunani tekshirib bo'lmadi %s: %s", chat_id, exc)
            return False
        status = str(getattr(member.status, "value", member.status))
        ok = status in MEMBER or (status == "restricted" and bool(getattr(member, "is_member", False)))
        if ok:
            self._cache[(chat_id, user_id)] = time.monotonic() + 60
        return ok

    async def is_bot_admin(self, chat_id: str) -> bool:
        try:
            member = await self.bot.get_chat_member(chat_id, self.bot.id)
        except TelegramAPIError:
            return False
        return str(getattr(member.status, "value", member.status)) in {"administrator", "creator"}

    async def send(self, chat_id, text: str, photo: str = "", button_text: str = "",
                   button_url: str = "", html: bool = True, buttons: list | None = None,
                   effect: str | None = None) -> bool:
        markup = keyboards.inline(buttons) if buttons else None
        if button_text and button_url:
            markup = InlineKeyboardMarkup(inline_keyboard=[[InlineKeyboardButton(text=button_text, url=button_url)]])
        extra = {} if html else {"parse_mode": None}
        for _ in range(3):
            try:
                if photo:
                    await self.bot.send_photo(chat_id, photo, caption=text, reply_markup=markup, **extra)
                else:
                    await effects.send(self.bot, chat_id, text, effect, reply_markup=markup, **extra)
                return True
            except TelegramRetryAfter as exc:
                await asyncio.sleep(exc.retry_after + 1)
            except TelegramAPIError as exc:
                log.info("Xabar yuborilmadi %s: %s", chat_id, exc)
                return False
        return False

    async def localize(self, user_id: int, lang: str) -> None:
        """Buyruqlar va menyu tugmasini foydalanuvchi tiliga o'tkazadi."""
        try:
            await self.bot.set_my_commands([BotCommand(command=c, description=tr(lang, d)) for c, d in COMMAND_LIST],
                                           scope=BotCommandScopeChat(chat_id=user_id))
            if self.webapp_url:
                await self.bot.set_chat_menu_button(chat_id=user_id, menu_button=MenuButtonWebApp(
                    text=tr(lang, "O'ynash"), web_app=WebAppInfo(url=f"{self.webapp_url}/app/")))
        except TelegramAPIError as exc:
            log.info("Til sozlanmadi %s: %s", user_id, exc)

    async def send_file(self, chat_id: int, name: str, blob: bytes) -> bool:
        try:
            await self.bot.send_document(chat_id, BufferedInputFile(blob, filename=name))
            return True
        except TelegramAPIError as exc:
            log.warning("Fayl yuborilmadi: %s", exc)
            return False
