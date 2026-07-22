from typing import Any

from sqlalchemy import text
from sqlalchemy.ext.asyncio import AsyncSession


async def find_card_candidates(
    session: AsyncSession, recognized_name: str, limit: int = 10
) -> list[dict[str, Any]]:
    query = text(
        """
        WITH candidates AS (
            SELECT
                cards.id,
                cards.oracle_id,
                cards.name,
                cards.set_code,
                cards.set_name,
                cards.collector_number,
                cards.released_at,
                cards.rarity,
                cards.image_uris,
                cards.prices,
                cards.purchase_uris,
                GREATEST(
                    similarity(lower(cards.name), lower(:name)),
                    similarity(lower(COALESCE(cards.printed_name, '')), lower(:name))
                ) AS score
            FROM scryfall_cards AS cards
            WHERE lower(cards.name) % lower(:name)
               OR lower(cards.printed_name) % lower(:name)

            UNION ALL

            SELECT
                cards.id,
                cards.oracle_id,
                cards.name,
                cards.set_code,
                cards.set_name,
                cards.collector_number,
                cards.released_at,
                cards.rarity,
                COALESCE(faces.image_uris, cards.image_uris) AS image_uris,
                cards.prices,
                cards.purchase_uris,
                GREATEST(
                    similarity(lower(faces.name), lower(:name)),
                    similarity(lower(COALESCE(faces.printed_name, '')), lower(:name))
                ) AS score
            FROM scryfall_card_faces AS faces
            JOIN scryfall_cards AS cards ON cards.id = faces.card_id
            WHERE lower(faces.name) % lower(:name)
               OR lower(faces.printed_name) % lower(:name)
        ),
        deduplicated AS (
            SELECT DISTINCT ON (id) *
            FROM candidates
            ORDER BY id, score DESC
        )
        SELECT *
        FROM deduplicated
        ORDER BY score DESC, released_at DESC NULLS LAST
        LIMIT :limit
        """
    )
    result = await session.execute(query, {"name": recognized_name, "limit": limit})
    return [dict(row) for row in result.mappings()]
