"""Til, mavzu, achko sotib olish va support."""
from pathlib import Path

from alembic import op

revision = "002"
down_revision = "001"
branch_labels = None
depends_on = None

SQL_FILE = Path(__file__).resolve().parent.parent / "sql" / "002_v2.sql"


def upgrade() -> None:
    for statement in SQL_FILE.read_text(encoding="utf-8").split(";\n"):
        if statement.strip():
            op.execute(statement)


def downgrade() -> None:
    op.execute("DROP TABLE IF EXISTS support_messages, topups CASCADE")
    for table, column in (("users", "lang"), ("users", "theme"), ("users", "state"), ("game_sessions", "chat_inputs")):
        op.execute(f"ALTER TABLE {table} DROP COLUMN {column}")
