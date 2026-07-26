from typing import Literal
from uuid import UUID

from pydantic import BaseModel, Field

from schemas.cards import CardCandidate


class OcrTextCandidate(BaseModel):
    text: str
    confidence: float = Field(ge=0, le=1)


class ScannedCard(BaseModel):
    mask_index: int = Field(ge=0)
    card_image: str | None = Field(
        description="WebP data URL of the card crop produced from the segmentation mask."
    )
    text: str = Field(description="Combined OCR text used for card-name matching.")
    texts: list[OcrTextCandidate] = Field(
        description="Individual OCR fragments and their confidence scores."
    )
    matches: list[CardCandidate] = Field(
        description="Scryfall printings ranked by visual and name similarity."
    )
    recognition_status: Literal[
        "confident", "ambiguous", "low_confidence", "visual_index_unavailable"
    ]
    recognition_source: Literal["title_and_visual", "global_visual", "none"]
    suggested_printing_id: UUID | None = None


class ScanResponse(BaseModel):
    results: list[ScannedCard]
