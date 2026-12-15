"""Bazaning to'liq nusxasi: gzip ichida JSON."""
import gzip
import json
from datetime import date, datetime

TABLES = ("users", "admins", "games", "game_sessions", "scores", "transactions", "orders", "referrals",
          "promocodes", "promocode_uses", "channels", "settings", "broadcasts", "admin_logs", "topups", "support_messages")
SERIALS = ("scores", "transactions", "orders", "promocodes", "channels", "broadcasts", "admin_logs", "topups",
           "support_messages")
DATETIME_COLUMNS = {"created_at", "updated_at", "started_at", "finished_at", "expires_at"}
DATE_COLUMNS = {"created_day", "day", "bonus_day"}


async def dump(database) -> bytes:
    async with database.tx() as db:
        await db.all("SET TRANSACTION ISOLATION LEVEL REPEATABLE READ")
        data = {table: await db.all(f"SELECT * FROM {table}") for table in TABLES}
    return gzip.compress(json.dumps(data, default=lambda v: v.isoformat(), ensure_ascii=False).encode())


def _revive(column: str, value):
    if value is not None and column in DATETIME_COLUMNS:
        return datetime.fromisoformat(value)
    if value is not None and column in DATE_COLUMNS:
        return date.fromisoformat(value)
    return value


async def restore(database, blob: bytes) -> None:
    """Faqat bo'sh (migratsiya qilingan) bazaga tiklaydi."""
    data = json.loads(gzip.decompress(blob))
    async with database.tx() as db:
        if (await db.one("SELECT COUNT(*) AS c FROM users"))["c"]:
            raise RuntimeError("Baza bo'sh emas, tiklash to'xtatildi.")
        await db.all("DELETE FROM games")
        await db.all("DELETE FROM settings")
        for table in TABLES:
            for row in data[table]:
                columns = list(row)
                if not all(c.replace("_", "").isalnum() for c in columns):
                    raise RuntimeError("Nusxa fayli buzilgan.")
                await db.all(f"INSERT INTO {table} ({', '.join(columns)}) VALUES ({', '.join(':' + c for c in columns)})",
                             **{c: _revive(c, row[c]) for c in columns})
        for table in SERIALS:
            await db.all(f"SELECT setval(pg_get_serial_sequence('{table}', 'id'), "
                         f"COALESCE((SELECT MAX(id) FROM {table}), 0) + 1, false)")
