import asyncio
import hashlib
from dataclasses import dataclass
from datetime import UTC, datetime
from io import BytesIO
from pathlib import Path
from typing import Any

import httpx
from PIL import Image
from sqlalchemy import text
from sqlalchemy.dialects.postgresql import insert
from sqlalchemy.ext.asyncio import AsyncSession
from tqdm import tqdm

from database.models import ScryfallCardVisualIndex
from services.ai import VisualEmbeddingModel
from services.scryfall import REQUEST_HEADERS
from services.visual_matching import embedding_to_bytes

PREPROCESSING_VERSION = "dinov2-art-full-v1"


@dataclass(frozen=True)
class VisualIndexSource:
    card_id: Any
    face_index: int
    art_uri: str
    card_uri: str
    fingerprint: str


def _image_uri(image_uris: dict[str, Any] | None, *names: str) -> str | None:
    if not image_uris:
        return None
    return next((image_uris[name] for name in names if image_uris.get(name)), None)


async def _load_sources(session: AsyncSession) -> list[VisualIndexSource]:
    result = await session.execute(
        text(
            """
            SELECT cards.id AS card_id, -1 AS face_index, cards.image_uris
            FROM scryfall_cards AS cards
            WHERE cards.lang = 'en'
              AND 'paper' = ANY(cards.games)
              AND cards.image_uris IS NOT NULL
            UNION ALL
            SELECT cards.id AS card_id, faces.face_index, faces.image_uris
            FROM scryfall_card_faces AS faces
            JOIN scryfall_cards AS cards ON cards.id = faces.card_id
            WHERE cards.lang = 'en'
              AND 'paper' = ANY(cards.games)
              AND faces.image_uris IS NOT NULL
            """
        )
    )
    sources = []
    for row in result.mappings():
        image_uris = row["image_uris"]
        art_uri = _image_uri(image_uris, "art_crop")
        card_uri = _image_uri(image_uris, "border_crop", "normal", "large", "png")
        if not art_uri or not card_uri:
            continue
        fingerprint = hashlib.sha256(f"{art_uri}\0{card_uri}".encode()).hexdigest()
        sources.append(
            VisualIndexSource(
                card_id=row["card_id"],
                face_index=row["face_index"],
                art_uri=art_uri,
                card_uri=card_uri,
                fingerprint=fingerprint,
            )
        )
    return sources


async def _ready_keys(
    session: AsyncSession, model_name: str
) -> set[tuple[Any, int, str]]:
    result = await session.execute(
        text(
            """
            SELECT card_id, face_index, source_fingerprint
            FROM scryfall_card_visual_index
            WHERE status = 'ready'
              AND model_name = :model_name
              AND preprocessing_version = :preprocessing_version
            """
        ),
        {
            "model_name": model_name,
            "preprocessing_version": PREPROCESSING_VERSION,
        },
    )
    return {
        (row["card_id"], row["face_index"], row["source_fingerprint"])
        for row in result.mappings()
    }


async def _download_image(
    client: httpx.AsyncClient,
    uri: str,
    cache_dir: Path,
    semaphore: asyncio.Semaphore,
) -> Image.Image:
    cache_path = cache_dir / f"{hashlib.sha256(uri.encode()).hexdigest()}.img"
    if cache_path.exists():
        return Image.open(cache_path).convert("RGB")

    last_error = None
    for attempt in range(3):
        try:
            async with semaphore:
                response = await client.get(uri)
                response.raise_for_status()
            break
        except (httpx.HTTPError, httpx.TimeoutException) as exc:
            last_error = exc
            if attempt == 2:
                raise
            await asyncio.sleep(2**attempt)
    else:
        raise RuntimeError(f"Image download failed: {last_error}")
    contents = response.content
    image = Image.open(BytesIO(contents)).convert("RGB")
    cache_path.write_bytes(contents)
    return image


async def _download_source(
    client: httpx.AsyncClient,
    source: VisualIndexSource,
    cache_dir: Path,
    semaphore: asyncio.Semaphore,
) -> tuple[VisualIndexSource, Image.Image, Image.Image]:
    art_image, card_image = await asyncio.gather(
        _download_image(client, source.art_uri, cache_dir, semaphore),
        _download_image(client, source.card_uri, cache_dir, semaphore),
    )
    return source, art_image, card_image


async def build_visual_index(
    session: AsyncSession,
    visual_model: VisualEmbeddingModel,
    cache_dir: Path,
    batch_size: int = 32,
    concurrency: int = 8,
) -> tuple[int, int]:
    cache_dir.mkdir(parents=True, exist_ok=True)
    sources = await _load_sources(session)
    ready = await _ready_keys(session, visual_model.model_name)
    pending = [
        source
        for source in sources
        if (source.card_id, source.face_index, source.fingerprint) not in ready
    ]
    indexed = 0
    failed = 0
    semaphore = asyncio.Semaphore(concurrency)

    async with httpx.AsyncClient(
        headers=REQUEST_HEADERS, timeout=60, follow_redirects=True
    ) as client:
        for offset in tqdm(
            range(0, len(pending), batch_size),
            desc="Indexing card images",
            unit="batch",
        ):
            batch = pending[offset : offset + batch_size]
            downloads = await asyncio.gather(
                *[
                    _download_source(client, source, cache_dir, semaphore)
                    for source in batch
                ],
                return_exceptions=True,
            )
            successful = [item for item in downloads if not isinstance(item, Exception)]
            rows = []
            if successful:
                images = [
                    image
                    for _, art_image, card_image in successful
                    for image in (art_image, card_image)
                ]
                embeddings = visual_model.embed(images)
                for index, (source, _, _) in enumerate(successful):
                    rows.append(
                        {
                            "card_id": source.card_id,
                            "face_index": source.face_index,
                            "model_name": visual_model.model_name,
                            "preprocessing_version": PREPROCESSING_VERSION,
                            "source_art_uri": source.art_uri,
                            "source_card_uri": source.card_uri,
                            "source_fingerprint": source.fingerprint,
                            "art_embedding": embedding_to_bytes(embeddings[index * 2]),
                            "full_card_embedding": embedding_to_bytes(
                                embeddings[index * 2 + 1]
                            ),
                            "status": "ready",
                            "error": None,
                            "indexed_at": datetime.now(UTC),
                        }
                    )
                indexed += len(successful)

            for source, download in zip(batch, downloads, strict=True):
                if isinstance(download, Exception):
                    rows.append(
                        {
                            "card_id": source.card_id,
                            "face_index": source.face_index,
                            "model_name": visual_model.model_name,
                            "preprocessing_version": PREPROCESSING_VERSION,
                            "source_art_uri": source.art_uri,
                            "source_card_uri": source.card_uri,
                            "source_fingerprint": source.fingerprint,
                            "art_embedding": None,
                            "full_card_embedding": None,
                            "status": "failed",
                            "error": str(download)[:1000],
                            "indexed_at": datetime.now(UTC),
                        }
                    )
                    failed += 1

            if rows:
                statement = insert(ScryfallCardVisualIndex).values(rows)
                excluded = statement.excluded
                await session.execute(
                    statement.on_conflict_do_update(
                        index_elements=[
                            ScryfallCardVisualIndex.card_id,
                            ScryfallCardVisualIndex.face_index,
                        ],
                        set_={
                            column.name: getattr(excluded, column.name)
                            for column in ScryfallCardVisualIndex.__table__.columns
                            if column.name not in {"id", "card_id", "face_index"}
                        },
                    )
                )
                await session.commit()

    return indexed, failed
