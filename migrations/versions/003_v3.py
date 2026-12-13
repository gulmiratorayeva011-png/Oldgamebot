"""Yangi o'yinlar va admin qoralamasi."""
from pathlib import Path

from alembic import op

revision = "003"
down_revision = "002"
branch_labels = None
depends_on = None

SQL_FILE = Path(__file__).resolve().parent.parent / "sql" / "003_v3.sql"


def upgrade() -> None:
    for statement in SQL_FILE.read_text(encoding="utf-8").split(";\n"):
        if statement.strip():
            op.execute(statement)


def downgrade() -> None:
    op.execute("DELETE FROM games WHERE slug IN ('galaxy', 'racer', 'jumper', 'stack', 'mines', 'xo')")
    op.execute("ALTER TABLE users DROP COLUMN draft")
    op.execute("ALTER TABLE games DROP COLUMN chat")
