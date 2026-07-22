from database.connection import DatabaseDep
from fastapi import APIRouter, Query
from repositories.cards import find_card_candidates

cards_router = APIRouter(prefix="/cards", tags=["Cards"])


@cards_router.get("/search")
async def search_cards(
    db: DatabaseDep,
    query: str = Query(alias="q", min_length=2, max_length=200),
    limit: int = Query(default=10, ge=1, le=50),
):
    return {"results": await find_card_candidates(db, query, limit)}
