from aiogram import BaseMiddleware

from services.errors import AppError
from services.security import RateLimiter


class Throttle(BaseMiddleware):
    def __init__(self):
        self.limiter = RateLimiter(20, 30)

    async def __call__(self, handler, event, data):
        user = data.get("event_from_user")
        if user:
            try:
                self.limiter.check(str(user.id))
            except AppError:
                return None
        return await handler(event, data)
