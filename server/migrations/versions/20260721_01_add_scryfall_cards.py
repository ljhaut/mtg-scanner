"""Add Scryfall card storage and fuzzy search.

Revision ID: 20260721_01
Revises:
Create Date: 2026-07-21
"""

import sqlalchemy as sa
from alembic import op
from sqlalchemy.dialects import postgresql

revision = "20260721_01"
down_revision = None
branch_labels = None
depends_on = None


def upgrade() -> None:
    op.execute("CREATE EXTENSION IF NOT EXISTS pg_trgm")

    op.create_table(
        "scryfall_cards",
        sa.Column("id", postgresql.UUID(as_uuid=True), primary_key=True),
        sa.Column("oracle_id", postgresql.UUID(as_uuid=True)),
        sa.Column("name", sa.Text(), nullable=False),
        sa.Column("printed_name", sa.Text()),
        sa.Column("lang", sa.Text(), nullable=False),
        sa.Column("layout", sa.Text(), nullable=False),
        sa.Column("mana_cost", sa.Text()),
        sa.Column("cmc", sa.Numeric()),
        sa.Column("type_line", sa.Text()),
        sa.Column("oracle_text", sa.Text()),
        sa.Column("power", sa.Text()),
        sa.Column("toughness", sa.Text()),
        sa.Column("loyalty", sa.Text()),
        sa.Column("colors", postgresql.ARRAY(sa.Text()), nullable=False),
        sa.Column("color_identity", postgresql.ARRAY(sa.Text()), nullable=False),
        sa.Column("keywords", postgresql.ARRAY(sa.Text()), nullable=False),
        sa.Column("set_id", postgresql.UUID(as_uuid=True), nullable=False),
        sa.Column("set_code", sa.Text(), nullable=False),
        sa.Column("set_name", sa.Text(), nullable=False),
        sa.Column("collector_number", sa.Text(), nullable=False),
        sa.Column("rarity", sa.Text(), nullable=False),
        sa.Column("released_at", sa.Date()),
        sa.Column("artist", sa.Text()),
        sa.Column("image_uris", postgresql.JSONB()),
        sa.Column("card_faces", postgresql.JSONB()),
        sa.Column("legalities", postgresql.JSONB(), nullable=False),
        sa.Column("games", postgresql.ARRAY(sa.Text()), nullable=False),
        sa.Column("finishes", postgresql.ARRAY(sa.Text()), nullable=False),
        sa.Column("prices", postgresql.JSONB(), nullable=False),
        sa.Column("raw_data", postgresql.JSONB(), nullable=False),
        sa.Column(
            "imported_at",
            sa.DateTime(timezone=True),
            server_default=sa.func.now(),
            nullable=False,
        ),
    )
    op.create_index("ix_scryfall_cards_oracle_id", "scryfall_cards", ["oracle_id"])
    op.create_index(
        "ix_scryfall_cards_set_collector",
        "scryfall_cards",
        ["set_code", "collector_number"],
    )
    op.execute(
        "CREATE INDEX ix_scryfall_cards_name_trgm "
        "ON scryfall_cards USING gin (lower(name) gin_trgm_ops)"
    )
    op.execute(
        "CREATE INDEX ix_scryfall_cards_printed_name_trgm "
        "ON scryfall_cards USING gin (lower(printed_name) gin_trgm_ops)"
    )

    op.create_table(
        "scryfall_card_faces",
        sa.Column("id", sa.BigInteger(), primary_key=True, autoincrement=True),
        sa.Column(
            "card_id",
            postgresql.UUID(as_uuid=True),
            sa.ForeignKey("scryfall_cards.id", ondelete="CASCADE"),
            nullable=False,
        ),
        sa.Column("face_index", sa.SmallInteger(), nullable=False),
        sa.Column("name", sa.Text(), nullable=False),
        sa.Column("printed_name", sa.Text()),
        sa.Column("mana_cost", sa.Text()),
        sa.Column("type_line", sa.Text()),
        sa.Column("oracle_text", sa.Text()),
        sa.Column("image_uris", postgresql.JSONB()),
        sa.UniqueConstraint("card_id", "face_index"),
    )
    op.create_index(
        "ix_scryfall_card_faces_card_id", "scryfall_card_faces", ["card_id"]
    )
    op.execute(
        "CREATE INDEX ix_scryfall_card_faces_name_trgm "
        "ON scryfall_card_faces USING gin (lower(name) gin_trgm_ops)"
    )
    op.execute(
        "CREATE INDEX ix_scryfall_card_faces_printed_name_trgm "
        "ON scryfall_card_faces USING gin (lower(printed_name) gin_trgm_ops)"
    )

    op.create_table(
        "scryfall_bulk_imports",
        sa.Column("id", sa.Integer(), primary_key=True, autoincrement=True),
        sa.Column("bulk_type", sa.Text(), nullable=False),
        sa.Column("scryfall_updated_at", sa.DateTime(timezone=True)),
        sa.Column(
            "downloaded_at",
            sa.DateTime(timezone=True),
            server_default=sa.func.now(),
            nullable=False,
        ),
        sa.Column("card_count", sa.Integer()),
        sa.Column("download_uri", sa.Text(), nullable=False),
        sa.Column("succeeded", sa.Boolean(), nullable=False),
    )


def downgrade() -> None:
    op.drop_table("scryfall_bulk_imports")
    op.drop_index(
        "ix_scryfall_card_faces_printed_name_trgm",
        table_name="scryfall_card_faces",
    )
    op.drop_index("ix_scryfall_card_faces_name_trgm", table_name="scryfall_card_faces")
    op.drop_table("scryfall_card_faces")
    op.drop_index("ix_scryfall_cards_printed_name_trgm", table_name="scryfall_cards")
    op.drop_index("ix_scryfall_cards_name_trgm", table_name="scryfall_cards")
    op.drop_table("scryfall_cards")
