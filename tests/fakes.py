"""Sinov muhiti: soxta Telegram va toza baza."""
import hashlib
import hmac
import json
import time
from pathlib import Path
from urllib.parse import urlencode

from config.settings import Settings
from tests.pgmini import Database, Pg

TOKEN = "123456:TEST-TOKEN"
SUPER = 1000
SQL = Path(__file__).resolve().parent.parent / "migrations" / "sql" / "001_init.sql"


def settings():
    return Settings(TOKEN, SUPER, "unused", "https://example.test", 8000, False, 5)


def fresh_database(name):
    admin = Pg()
    admin.script(f"DROP DATABASE IF EXISTS {name} WITH (FORCE)")
    admin.script(f"CREATE DATABASE {name}")
    admin.close()
    pg = Pg(name)
    # Migratsiya fayli xuddi Alembic bajarganidek bo'lib yuboriladi.
    for file in sorted(SQL.parent.glob("*.sql")):
        for statement in file.read_text(encoding="utf-8").split(";\n"):
            if statement.strip():
                pg.query(statement, {})
    pg.close()
    return Database(name)


class FakeTelegram:
    bot_username = "test_game_bot"

    def __init__(self):
        self.subscribed = set()
        self.sent = []
        self.files = []
        self.localized = []
        self.messages = []

    async def is_member(self, chat, user_id):
        return (chat, user_id) in self.subscribed

    async def is_bot_admin(self, chat):
        return True

    async def localize(self, user_id, lang):
        self.localized.append((user_id, lang))

    async def send(self, chat_id, text, **kwargs):
        self.sent.append((chat_id, text))
        self.messages.append((chat_id, text, kwargs))
        return True

    async def send_file(self, chat_id, name, blob):
        self.files.append((chat_id, name, blob))
        return True


def init_data(user_id, name="Ali", age=0, token=TOKEN):
    pairs = {"auth_date": str(int(time.time()) - age), "query_id": "q",
             "user": json.dumps({"id": user_id, "first_name": name, "username": f"user{user_id}"})}
    check = "\n".join(f"{k}={pairs[k]}" for k in sorted(pairs))
    secret = hmac.new(b"WebAppData", token.encode(), hashlib.sha256).digest()
    pairs["hash"] = hmac.new(secret, check.encode(), hashlib.sha256).hexdigest()
    return urlencode(pairs)
