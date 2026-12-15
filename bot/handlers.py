"""Telegram hodisalarini bot/flow.py ga ulaydi."""
import logging

from aiogram import F, Router
from aiogram.exceptions import TelegramAPIError
from aiogram.filters import Command, CommandObject, CommandStart
from aiogram.types import CallbackQuery, Message

from bot import effects, flow, keyboards

log = logging.getLogger("handlers")
router = Router()
router.message.filter(F.chat.type == "private")


def tg_dict(user) -> dict:
    return {"id": user.id, "username": user.username, "first_name": user.first_name}


def parse_referrer(args: str | None) -> int | None:
    if args and args.startswith("ref_") and args[4:].isdigit() and len(args) < 23:
        return int(args[4:])
    return None


async def deliver(telegram, chat_id: int, replies: list, source=None) -> None:
    for item in replies:
        if not item.text:
            continue
        markup = None
        if item.menu:
            markup = keyboards.reply(item.menu)
        elif item.buttons:
            markup = keyboards.inline(item.buttons)
        try:
            if item.edit and source is not None:
                await source.edit_text(item.text, reply_markup=markup)
            else:
                await effects.send(telegram.bot, chat_id, item.text, item.effect, reply_markup=markup)
        except TelegramAPIError as exc:
            log.info("Javob yuborilmadi: %s", exc)


def make_context(database, settings, telegram):
    from backend.api import Context
    return Context(database, settings, telegram)


@router.message(CommandStart())
async def start(message: Message, command: CommandObject, database, settings, telegram):
    ctx = make_context(database, settings, telegram)
    replies = await flow.start(ctx, tg_dict(message.from_user), parse_referrer(command.args))
    await deliver(telegram, message.chat.id, replies)


@router.message(Command(*flow.COMMANDS))
async def commands(message: Message, command: CommandObject, database, settings, telegram):
    ctx = make_context(database, settings, telegram)
    replies = await flow.command(ctx, tg_dict(message.from_user), command.command.lower())
    await deliver(telegram, message.chat.id, replies)


@router.message(F.photo)
async def photo(message: Message, database, settings, telegram):
    ctx = make_context(database, settings, telegram)
    largest = message.photo[-1]
    replies = await flow.photo(ctx, tg_dict(message.from_user), largest.file_id, largest.file_unique_id,
                               message.caption or "")
    await deliver(telegram, message.chat.id, replies)


@router.message(F.text)
async def text(message: Message, database, settings, telegram):
    ctx = make_context(database, settings, telegram)
    replies = await flow.text(ctx, tg_dict(message.from_user), message.text)
    await deliver(telegram, message.chat.id, replies)


@router.callback_query()
async def callback(call: CallbackQuery, database, settings, telegram):
    ctx = make_context(database, settings, telegram)
    replies = await flow.callback(ctx, tg_dict(call.from_user), call.data or "")
    alert = next((r.alert for r in replies if r.alert), None)
    try:
        await call.answer(alert, show_alert=bool(alert))
    except TelegramAPIError as exc:
        log.info("Callback javobi yuborilmadi: %s", exc)
    await deliver(telegram, call.from_user.id, replies, call.message if hasattr(call.message, "edit_text") else None)
