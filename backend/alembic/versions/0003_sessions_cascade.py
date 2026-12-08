"""Make sessions.organiser_id cascade on delete (US-024, AC-065).

A database already migrated to 0002 before the foreign key there was fixed to
cascade still has the non-cascading constraint; this makes every environment match
app/models.py regardless of when it first ran 0002.

Revision ID: 0003
Revises: 0002
"""

from alembic import op

revision: str = "0003"
down_revision: str | None = "0002"
branch_labels: str | None = None
depends_on: str | None = None

_CONSTRAINT = "sessions_organiser_id_fkey"


def upgrade() -> None:
    op.drop_constraint(_CONSTRAINT, "sessions", type_="foreignkey")
    op.create_foreign_key(
        _CONSTRAINT,
        "sessions",
        "users",
        ["organiser_id"],
        ["id"],
        ondelete="CASCADE",
    )


def downgrade() -> None:
    op.drop_constraint(_CONSTRAINT, "sessions", type_="foreignkey")
    op.create_foreign_key(
        _CONSTRAINT,
        "sessions",
        "users",
        ["organiser_id"],
        ["id"],
    )
