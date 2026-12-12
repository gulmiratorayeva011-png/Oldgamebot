"""Telegram initData tekshiruvi va so'rovlar chegarasi."""
import hashlib
import hmac
import json
import time
from collections import defaultdict, deque
from urllib.parse import parse_qsl

from services.errors import AppError


def verify_init_data(init_data: str, bot_token: str, max_age: int = 86400) -> dict:
    try:
        pairs = dict(parse_qsl(init_data, keep_blank_values=True, strict_parsing=True))
        received = pairs.pop("hash")
        check = "\n".join(f"{k}={pairs[k]}" for k in sorted(pairs))
        secret = hmac.new(b"WebAppData", bot_token.encode(), hashlib.sha256).digest()
        expected = hmac.new(secret, check.encode(), hashlib.sha256).hexdigest()
        if not hmac.compare_digest(expected.encode(), received.encode()):
            raise ValueError("hash")
        if time.time() - int(pairs["auth_date"]) > max_age:
            raise ValueError("expired")
        user = json.loads(pairs["user"])
        int(user["id"])
        return user
    except (ValueError, KeyError, TypeError) as exc:
        raise AppError("Ilovani Telegram ichida qaytadan oching.", 401) from exc


class RateLimiter:
    """Xotiradagi oynali chegara (bitta server nusxasi uchun)."""

    def __init__(self, limit: int = 90, window: float = 60.0):
        self.limit, self.window = limit, window
        self.hits: dict[str, deque] = defaultdict(deque)

    def check(self, key: str) -> None:
        now = time.monotonic()
        queue = self.hits[key]
        while queue and now - queue[0] > self.window:
            queue.popleft()
        if len(queue) >= self.limit:
            raise AppError("Juda ko'p so'rov. Biroz kuting.", 429)
        queue.append(now)
        if len(self.hits) > 20000:
            for k in [k for k, q in self.hits.items() if not q or now - q[-1] > self.window]:
                del self.hits[k]
