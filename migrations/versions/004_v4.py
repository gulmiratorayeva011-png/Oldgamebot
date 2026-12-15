"""Kunlik bonus va yana 3 ta o'yin."""
from pathlib import Path

from alembic import op

revision = "004"
down_revision = "003"
branch_labels = None
depends_on = None

SQL_FILE = Path(__file__).resolve().parent.parent / "sql" / "004_v4.sql"


def upgrade() -> None:
    for statement in SQL_FILE.read_text(encoding="utf-8").split(";\n"):
        if statement.strip():
            op.execute(statement)


def downgrade() -> None:
    op.execute("DELETE FROM games WHERE slug IN ('ninja', 'knife', 'mole')")
    op.execute("DELETE FROM settings WHERE key IN ('daily_bonus', 'task_rewards')")
    op.execute("ALTER TABLE users DROP COLUMN streak")
    op.execute("ALTER TABLE users DROP COLUMN bonus_day")
