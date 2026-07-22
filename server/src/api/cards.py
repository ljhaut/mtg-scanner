from database.connection import DatabaseDep
from fastapi import APIRouter, Query
from repositories.cards import find_card_candidates
from schemas.cards import CardSearchResponse

cards_router = APIRouter(prefix="/cards", tags=["Cards"])


@cards_router.get(
    "/search",
    response_model=CardSearchResponse,
    response_model_exclude_none=True,
)
async def search_cards(
    db: DatabaseDep,
    query: str = Query(alias="q", min_length=2, max_length=200),
    limit: int = Query(default=10, ge=1, le=50),
) -> CardSearchResponse:
    return CardSearchResponse(
        results=await find_card_candidates(db, query, limit)
    )
