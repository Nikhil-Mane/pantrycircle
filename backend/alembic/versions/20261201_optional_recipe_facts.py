"""calories, protein and cost become optional

Revision ID: b7e2f4a19c03
Revises: 62cfda35e818
Create Date: 2026-12-01 17:30:00
"""

from collections.abc import Sequence

import sqlalchemy as sa
from alembic import op

revision: str = "b7e2f4a19c03"
down_revision: str | None = "62cfda35e818"
branch_labels: str | Sequence[str] | None = None
depends_on: str | Sequence[str] | None = None

_COLUMNS = (
    ("calories", sa.Integer()),
    ("protein_grams", sa.Integer()),
    ("cost_amount", sa.Numeric(8, 2)),
)


def upgrade() -> None:
    for name, column_type in _COLUMNS:
        op.alter_column("recipes", name, existing_type=column_type, nullable=True)


def downgrade() -> None:
    # The old columns need a value, so unknown ones become zero.
    for name, column_type in _COLUMNS:
        column = sa.column(name, column_type)
        recipes = sa.table("recipes", column)
        op.execute(sa.update(recipes).where(column.is_(None)).values({name: 0}))
        op.alter_column("recipes", name, existing_type=column_type, nullable=False)
