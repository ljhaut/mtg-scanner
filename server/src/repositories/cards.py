from typing import Any

from sqlalchemy import text
from sqlalchemy.ext.asyncio import AsyncSession

MAX_SCAN_CANDIDATES = 500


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


async def find_scan_card_candidates(
    session: AsyncSession,
    recognized_name: str,
    limit: int | None = MAX_SCAN_CANDIDATES,
) -> list[dict[str, Any]]:
    """Return printings for the best title identity found by fuzzy OCR matching."""
    limit_clause = "LIMIT :limit" if limit is not None else ""
    query = text(
        f"""
        WITH searchable_names AS (
            SELECT
                COALESCE(cards.oracle_id, cards.id) AS identity_id,
                GREATEST(
                    similarity(lower(cards.name), lower(:name)),
                    similarity(
                        lower(COALESCE(cards.printed_name, '')), lower(:name)
                    )
                ) AS name_score
            FROM scryfall_cards AS cards
            WHERE cards.lang = 'en'
              AND 'paper' = ANY(cards.games)
              AND (
                  lower(cards.name) % lower(:name)
                  OR lower(COALESCE(cards.printed_name, '')) % lower(:name)
              )
            UNION ALL
            SELECT
                COALESCE(cards.oracle_id, cards.id) AS identity_id,
                GREATEST(
                    similarity(lower(faces.name), lower(:name)),
                    similarity(
                        lower(COALESCE(faces.printed_name, '')), lower(:name)
                    )
                ) AS name_score
            FROM scryfall_card_faces AS faces
            JOIN scryfall_cards AS cards ON cards.id = faces.card_id
            WHERE cards.lang = 'en'
              AND 'paper' = ANY(cards.games)
              AND (
                  lower(faces.name) % lower(:name)
                  OR lower(COALESCE(faces.printed_name, '')) % lower(:name)
              )
        ),
        matched_identity AS (
            SELECT identity_id
            FROM searchable_names
            ORDER BY name_score DESC
            LIMIT 1
        )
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
        JOIN matched_identity AS matched
          ON COALESCE(cards.oracle_id, cards.id) = matched.identity_id
        WHERE cards.lang = 'en'
          AND 'paper' = ANY(cards.games)
        ORDER BY cards.released_at DESC NULLS LAST, cards.set_code,
                 cards.collector_number
        {limit_clause}
        """
    )
    parameters: dict[str, Any] = {"name": recognized_name}
    if limit is not None:
        parameters["limit"] = limit
    result = await session.execute(query, parameters)
    return [dict(row) for row in result.mappings()]


async def find_visual_index_entries(
    session: AsyncSession, card_ids: list[Any]
) -> list[dict[str, Any]]:
    if not card_ids:
        return []
    query = text(
        """
        SELECT card_id, face_index, art_embedding, full_card_embedding,
               source_fingerprint
        FROM scryfall_card_visual_index
        WHERE card_id = ANY(CAST(:card_ids AS uuid[]))
          AND status = 'ready'
          AND art_embedding IS NOT NULL
          AND full_card_embedding IS NOT NULL
        """
    )
    result = await session.execute(query, {"card_ids": card_ids})
    return [dict(row) for row in result.mappings()]


async def load_global_art_index_entries(
    session: AsyncSession,
) -> list[dict[str, Any]]:
    query = text(
        """
        SELECT visual.card_id, visual.art_embedding
        FROM scryfall_card_visual_index AS visual
        JOIN scryfall_cards AS cards ON cards.id = visual.card_id
        WHERE visual.status = 'ready'
          AND visual.art_embedding IS NOT NULL
          AND cards.lang = 'en'
          AND 'paper' = ANY(cards.games)
        """
    )
    result = await session.execute(query)
    return [dict(row) for row in result.mappings()]


async def find_card_candidates_by_ids(
    session: AsyncSession, card_ids: list[Any]
) -> list[dict[str, Any]]:
    if not card_ids:
        return []
    query = text(
        """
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
            0.0::real AS score
        FROM scryfall_cards AS cards
        WHERE cards.id = ANY(CAST(:card_ids AS uuid[]))
        """
    )
    result = await session.execute(query, {"card_ids": card_ids})
    candidates_by_id = {row["id"]: dict(row) for row in result.mappings()}
    return [
        candidates_by_id[card_id] for card_id in card_ids if card_id in candidates_by_id
    ]
