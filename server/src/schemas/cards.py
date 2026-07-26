from datetime import date
from uuid import UUID

from pydantic import BaseModel, ConfigDict, Field


class ScryfallImageUris(BaseModel):
    model_config = ConfigDict(extra="allow")

    small: str | None = None
    normal: str | None = None
    large: str | None = None
    png: str | None = None
    art_crop: str | None = None
    border_crop: str | None = None


class ScryfallPrices(BaseModel):
    model_config = ConfigDict(extra="allow")

    usd: str | None = Field(default=None, description="Non-foil price in USD.")
    usd_foil: str | None = Field(default=None, description="Foil price in USD.")
    usd_etched: str | None = Field(
        default=None, description="Etched-foil price in USD."
    )
    eur: str | None = Field(default=None, description="Non-foil price in EUR.")
    eur_foil: str | None = Field(default=None, description="Foil price in EUR.")
    tix: str | None = Field(
        default=None, description="Magic Online price in event tickets."
    )


class ScryfallPurchaseUris(BaseModel):
    model_config = ConfigDict(extra="allow")

    tcgplayer: str | None = Field(
        default=None, description="Purchase link for TCGplayer."
    )
    cardmarket: str | None = Field(
        default=None, description="Purchase link for Cardmarket."
    )
    cardhoarder: str | None = Field(
        default=None, description="Purchase link for Cardhoarder."
    )


class CardCandidate(BaseModel):
    id: UUID = Field(description="Scryfall UUID for this specific printing.")
    oracle_id: UUID | None = Field(
        description="Shared Scryfall UUID for the card across its printings."
    )
    name: str
    set_code: str
    set_name: str
    collector_number: str
    released_at: date | None
    rarity: str
    image_uris: ScryfallImageUris | None
    prices: ScryfallPrices
    purchase_uris: ScryfallPurchaseUris | None
    score: float = Field(
        ge=0,
        le=1,
        description="PostgreSQL trigram similarity score; 1 is an exact match.",
    )
    name_score: float | None = Field(default=None, ge=0, le=1)
    art_score: float | None = Field(default=None, ge=-1, le=1)
    full_card_score: float | None = Field(default=None, ge=-1, le=1)
    visual_score: float | None = Field(default=None, ge=-1, le=1)


class CardSearchResponse(BaseModel):
    results: list[CardCandidate]
