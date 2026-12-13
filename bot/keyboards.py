from aiogram.types import (InlineKeyboardButton, InlineKeyboardMarkup, KeyboardButton, ReplyKeyboardMarkup,
                           WebAppInfo)

from bot.flow import style_of


def _button(button: tuple) -> InlineKeyboardButton:
    label, kind, value = button[:3]
    style = style_of(button)
    if kind == "app":
        return InlineKeyboardButton(text=label, web_app=WebAppInfo(url=value), style=style)
    if kind == "url":
        return InlineKeyboardButton(text=label, url=value, style=style)
    return InlineKeyboardButton(text=label, callback_data=value, style=style)


def inline(rows: list) -> InlineKeyboardMarkup:
    return InlineKeyboardMarkup(inline_keyboard=[[_button(b) for b in row] for row in rows])


def reply(rows: list) -> ReplyKeyboardMarkup:
    return ReplyKeyboardMarkup(keyboard=[[KeyboardButton(text=t, style=style) for t, style in row] for row in rows],
                               resize_keyboard=True, is_persistent=True)
