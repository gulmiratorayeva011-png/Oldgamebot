from aiogram.types import InlineKeyboardButton, InlineKeyboardMarkup, WebAppInfo


def app_button(settings, text: str, tab: str = "home") -> list:
    return [InlineKeyboardButton(text=text, web_app=WebAppInfo(url=f"{settings.webapp_url}/app/?tab={tab}"))]


def markup(*rows) -> InlineKeyboardMarkup:
    return InlineKeyboardMarkup(inline_keyboard=list(rows))


def subscribe(channels: list) -> InlineKeyboardMarkup:
    rows = [[InlineKeyboardButton(text=f"📢 {c['title']}", url=c["url"])] for c in channels]
    rows.append([InlineKeyboardButton(text="✅ Obuna bo'ldim", callback_data="check_sub")])
    return markup(*rows)
