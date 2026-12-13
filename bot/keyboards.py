from aiogram.types import (InlineKeyboardButton, InlineKeyboardMarkup, KeyboardButton, ReplyKeyboardMarkup,
                           WebAppInfo)


def _button(label: str, kind: str, value: str) -> InlineKeyboardButton:
    if kind == "app":
        return InlineKeyboardButton(text=label, web_app=WebAppInfo(url=value))
    if kind == "url":
        return InlineKeyboardButton(text=label, url=value)
    return InlineKeyboardButton(text=label, callback_data=value)


def inline(rows: list) -> InlineKeyboardMarkup:
    return InlineKeyboardMarkup(inline_keyboard=[[_button(*b) for b in row] for row in rows])


def reply(rows: list) -> ReplyKeyboardMarkup:
    return ReplyKeyboardMarkup(keyboard=[[KeyboardButton(text=t) for t in row] for row in rows],
                               resize_keyboard=True, is_persistent=True)
