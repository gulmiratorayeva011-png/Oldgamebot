"""SQLAlchemy ulanishi. Barcha so'rovlar bog'langan parametrlar bilan (SQL injection'dan himoya)."""
from contextlib import asynccontextmanager

from sqlalchemy import text
from sqlalchemy.ext.asyncio import create_async_engine

from config.settings import async_dsn


class Connection:
    def __init__(self, conn):
        self._conn = conn

    async def all(self, sql: str, /, **params) -> list[dict]:
        result = await self._conn.execute(text(sql), params)
        return [dict(row) for row in result.mappings()] if result.returns_rows else []

    async def one(self, sql: str, /, **params) -> dict | None:
        rows = await self.all(sql, **params)
        return rows[0] if rows else None


class Database:
    def __init__(self, url: str):
        self.engine = create_async_engine(async_dsn(url), pool_size=10, max_overflow=10, pool_pre_ping=True)

    @asynccontextmanager
    async def tx(self):
        """Bitta atomik tranzaksiya: xato bo'lsa hammasi bekor qilinadi."""
        async with self.engine.begin() as conn:
            yield Connection(conn)

    async def close(self) -> None:
        await self.engine.dispose()
