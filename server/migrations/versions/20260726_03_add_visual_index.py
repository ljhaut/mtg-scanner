"""Add persistent card visual index.

Revision ID: 20260726_03
Revises: 20260722_02
Create Date: 2026-07-26
"""

import sqlalchemy as sa
from alembic import op
from sqlalchemy.dialects import postgresql

revision = "20260726_03"
down_revision = "20260722_02"
branch_labels = None
depends_on = None


def upgrade() -> None:
    op.create_table(
        "scryfall_card_visual_index",
        sa.Column("id", sa.BigInteger(), primary_key=True, autoincrement=True),
        sa.Column(
            "card_id",
            postgresql.UUID(as_uuid=True),
            sa.ForeignKey("scryfall_cards.id", ondelete="CASCADE"),
            nullable=False,
        ),
        sa.Column("face_index", sa.SmallInteger(), nullable=False),
        sa.Column("model_name", sa.Text(), nullable=False),
        sa.Column("preprocessing_version", sa.Text(), nullable=False),
        sa.Column("source_art_uri", sa.Text()),
        sa.Column("source_card_uri", sa.Text()),
        sa.Column("source_fingerprint", sa.Text(), nullable=False),
        sa.Column("art_embedding", sa.LargeBinary()),
        sa.Column("full_card_embedding", sa.LargeBinary()),
        sa.Column("status", sa.Text(), nullable=False),
        sa.Column("error", sa.Text()),
        sa.Column("indexed_at", sa.DateTime(timezone=True)),
        sa.UniqueConstraint("card_id", "face_index"),
    )
    op.create_index(
        "ix_scryfall_card_visual_index_card_id",
        "scryfall_card_visual_index",
        ["card_id"],
    )
    op.create_index(
        "ix_scryfall_card_visual_index_status",
        "scryfall_card_visual_index",
        ["status"],
    )


def downgrade() -> None:
    op.drop_table("scryfall_card_visual_index")
