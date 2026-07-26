from datetime import date, datetime
from decimal import Decimal
from typing import Any
from uuid import UUID

from sqlalchemy import (
    ARRAY,
    BigInteger,
    Boolean,
    Date,
    DateTime,
    ForeignKey,
    Index,
    Integer,
    LargeBinary,
    Numeric,
    SmallInteger,
    Text,
    UniqueConstraint,
    func,
)
from sqlalchemy.dialects.postgresql import JSONB
from sqlalchemy.dialects.postgresql import UUID as PostgreSQLUUID
from sqlalchemy.orm import DeclarativeBase, Mapped, mapped_column, relationship


class Base(DeclarativeBase):
    pass


class ScryfallCard(Base):
    __tablename__ = "scryfall_cards"
    __table_args__ = (
        Index("ix_scryfall_cards_oracle_id", "oracle_id"),
        Index("ix_scryfall_cards_set_collector", "set_code", "collector_number"),
    )

    id: Mapped[UUID] = mapped_column(PostgreSQLUUID(as_uuid=True), primary_key=True)
    oracle_id: Mapped[UUID | None] = mapped_column(PostgreSQLUUID(as_uuid=True))
    name: Mapped[str] = mapped_column(Text, nullable=False)
    printed_name: Mapped[str | None] = mapped_column(Text)
    lang: Mapped[str] = mapped_column(Text, nullable=False)
    layout: Mapped[str] = mapped_column(Text, nullable=False)
    mana_cost: Mapped[str | None] = mapped_column(Text)
    cmc: Mapped[Decimal | None] = mapped_column(Numeric)
    type_line: Mapped[str | None] = mapped_column(Text)
    oracle_text: Mapped[str | None] = mapped_column(Text)
    power: Mapped[str | None] = mapped_column(Text)
    toughness: Mapped[str | None] = mapped_column(Text)
    loyalty: Mapped[str | None] = mapped_column(Text)
    colors: Mapped[list[str]] = mapped_column(ARRAY(Text), nullable=False, default=list)
    color_identity: Mapped[list[str]] = mapped_column(
        ARRAY(Text), nullable=False, default=list
    )
    keywords: Mapped[list[str]] = mapped_column(
        ARRAY(Text), nullable=False, default=list
    )
    set_id: Mapped[UUID] = mapped_column(PostgreSQLUUID(as_uuid=True), nullable=False)
    set_code: Mapped[str] = mapped_column(Text, nullable=False)
    set_name: Mapped[str] = mapped_column(Text, nullable=False)
    collector_number: Mapped[str] = mapped_column(Text, nullable=False)
    rarity: Mapped[str] = mapped_column(Text, nullable=False)
    released_at: Mapped[date | None] = mapped_column(Date)
    artist: Mapped[str | None] = mapped_column(Text)
    image_uris: Mapped[dict[str, Any] | None] = mapped_column(JSONB)
    card_faces: Mapped[list[dict[str, Any]] | None] = mapped_column(JSONB)
    legalities: Mapped[dict[str, str]] = mapped_column(JSONB, nullable=False)
    games: Mapped[list[str]] = mapped_column(ARRAY(Text), nullable=False, default=list)
    finishes: Mapped[list[str]] = mapped_column(
        ARRAY(Text), nullable=False, default=list
    )
    prices: Mapped[dict[str, str | None]] = mapped_column(JSONB, nullable=False)
    purchase_uris: Mapped[dict[str, str] | None] = mapped_column(JSONB)
    raw_data: Mapped[dict[str, Any]] = mapped_column(JSONB, nullable=False)
    imported_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), nullable=False, server_default=func.now()
    )

    faces: Mapped[list["ScryfallCardFace"]] = relationship(
        back_populates="card", cascade="all, delete-orphan"
    )
    visual_entries: Mapped[list["ScryfallCardVisualIndex"]] = relationship(
        back_populates="card", cascade="all, delete-orphan"
    )


class ScryfallCardFace(Base):
    __tablename__ = "scryfall_card_faces"
    __table_args__ = (
        UniqueConstraint("card_id", "face_index"),
        Index("ix_scryfall_card_faces_card_id", "card_id"),
    )

    id: Mapped[int] = mapped_column(BigInteger, primary_key=True, autoincrement=True)
    card_id: Mapped[UUID] = mapped_column(
        PostgreSQLUUID(as_uuid=True),
        ForeignKey("scryfall_cards.id", ondelete="CASCADE"),
        nullable=False,
    )
    face_index: Mapped[int] = mapped_column(SmallInteger, nullable=False)
    name: Mapped[str] = mapped_column(Text, nullable=False)
    printed_name: Mapped[str | None] = mapped_column(Text)
    mana_cost: Mapped[str | None] = mapped_column(Text)
    type_line: Mapped[str | None] = mapped_column(Text)
    oracle_text: Mapped[str | None] = mapped_column(Text)
    image_uris: Mapped[dict[str, Any] | None] = mapped_column(JSONB)

    card: Mapped[ScryfallCard] = relationship(back_populates="faces")


class ScryfallBulkImport(Base):
    __tablename__ = "scryfall_bulk_imports"

    id: Mapped[int] = mapped_column(Integer, primary_key=True, autoincrement=True)
    bulk_type: Mapped[str] = mapped_column(Text, nullable=False)
    scryfall_updated_at: Mapped[datetime | None] = mapped_column(
        DateTime(timezone=True)
    )
    downloaded_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), nullable=False, server_default=func.now()
    )
    card_count: Mapped[int | None] = mapped_column(Integer)
    download_uri: Mapped[str] = mapped_column(Text, nullable=False)
    succeeded: Mapped[bool] = mapped_column(Boolean, nullable=False, default=False)


class ScryfallCardVisualIndex(Base):
    __tablename__ = "scryfall_card_visual_index"
    __table_args__ = (
        UniqueConstraint("card_id", "face_index"),
        Index("ix_scryfall_card_visual_index_card_id", "card_id"),
        Index("ix_scryfall_card_visual_index_status", "status"),
    )

    id: Mapped[int] = mapped_column(BigInteger, primary_key=True, autoincrement=True)
    card_id: Mapped[UUID] = mapped_column(
        PostgreSQLUUID(as_uuid=True),
        ForeignKey("scryfall_cards.id", ondelete="CASCADE"),
        nullable=False,
    )
    face_index: Mapped[int] = mapped_column(SmallInteger, nullable=False, default=-1)
    model_name: Mapped[str] = mapped_column(Text, nullable=False)
    preprocessing_version: Mapped[str] = mapped_column(Text, nullable=False)
    source_art_uri: Mapped[str | None] = mapped_column(Text)
    source_card_uri: Mapped[str | None] = mapped_column(Text)
    source_fingerprint: Mapped[str] = mapped_column(Text, nullable=False)
    art_embedding: Mapped[bytes | None] = mapped_column(LargeBinary)
    full_card_embedding: Mapped[bytes | None] = mapped_column(LargeBinary)
    status: Mapped[str] = mapped_column(Text, nullable=False)
    error: Mapped[str | None] = mapped_column(Text)
    indexed_at: Mapped[datetime | None] = mapped_column(DateTime(timezone=True))

    card: Mapped[ScryfallCard] = relationship(back_populates="visual_entries")
