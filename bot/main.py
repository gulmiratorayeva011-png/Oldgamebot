import asyncio
import logging

from aiogram import Bot, Dispatcher
from aiogram.client.default import DefaultBotProperties
from aiogram.types import BotCommand, ErrorEvent, MenuButtonWebApp, WebAppInfo

from bot.handlers import router
from bot.middleware import Throttle

log = logging.getLogger("bot")
COMMANDS = [("start", "Boshlash"), ("profile", "Profil"), ("balance", "Balans"), ("games", "O'yinlar"),
            ("top", "Reyting"), ("referral", "Referal"), ("shop", "Do'kon"), ("help", "Yordam")]


def create_bot(settings) -> Bot:
    return Bot(settings.bot_token, default=DefaultBotProperties(parse_mode="HTML"))


def create_dispatcher() -> Dispatcher:
    dp = Dispatcher()
    throttle = Throttle()
    dp.message.outer_middleware(throttle)
    dp.callback_query.outer_middleware(throttle)
    dp.include_router(router)

    @dp.errors()
    async def on_error(event: ErrorEvent):
        log.error("Bot xatosi", exc_info=event.exception)
        return True

    return dp


async def run_polling(bot: Bot, database, settings, telegram) -> None:
    dp = create_dispatcher()
    while True:
        try:
            await bot.delete_webhook()
            await bot.set_my_commands([BotCommand(command=c, description=d) for c, d in COMMANDS])
            await bot.set_chat_menu_button(menu_button=MenuButtonWebApp(
                text="O'ynash", web_app=WebAppInfo(url=f"{settings.webapp_url}/app/")))
            await dp.start_polling(bot, database=database, settings=settings, telegram=telegram,
                                   handle_signals=False, close_bot_session=False)
            return
        except asyncio.CancelledError:
            raise
        except Exception:
            log.exception("Polling to'xtadi, 10 soniyadan keyin qayta uriniladi")
            await asyncio.sleep(10)
