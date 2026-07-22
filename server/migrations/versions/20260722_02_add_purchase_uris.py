"""Add Scryfall purchase URIs.

Revision ID: 20260722_02
Revises: 20260721_01
Create Date: 2026-07-22
"""

import sqlalchemy as sa
from alembic import op
from sqlalchemy.dialects import postgresql


revision = "20260722_02"
down_revision = "20260721_01"
branch_labels = None
depends_on = None


def upgrade() -> None:
    op.add_column(
        "scryfall_cards",
        sa.Column("purchase_uris", postgresql.JSONB(), nullable=True),
    )
    op.execute(
        "UPDATE scryfall_cards "
        "SET purchase_uris = raw_data -> 'purchase_uris' "
        "WHERE raw_data ? 'purchase_uris'"
    )


def downgrade() -> None:
    op.drop_column("scryfall_cards", "purchase_uris")
