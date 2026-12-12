"""Boshlang'ich jadvallar."""
from pathlib import Path

from alembic import op

revision = "001"
down_revision = None
branch_labels = None
depends_on = None

SQL_FILE = Path(__file__).resolve().parent.parent / "sql" / "001_init.sql"
TABLES = ("admin_logs broadcasts settings channels promocode_uses promocodes referrals orders "
          "transactions scores game_sessions games admins users").split()


def upgrade() -> None:
    # asyncpg bir so'rovda bitta buyruq qabul qiladi, shuning uchun bo'lib yuboriladi.
    for statement in SQL_FILE.read_text(encoding="utf-8").split(";\n"):
        if statement.strip():
            op.execute(statement)


def downgrade() -> None:
    for table in TABLES:
        op.execute(f"DROP TABLE IF EXISTS {table} CASCADE")
