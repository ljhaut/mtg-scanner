import gzip
import json
import tempfile
from datetime import UTC, date, datetime
from decimal import Decimal
from pathlib import Path
from typing import Any
from uuid import UUID

import httpx
import ijson
from sqlalchemy import delete
from sqlalchemy.dialects.postgresql import insert
from sqlalchemy.ext.asyncio import AsyncSession
from tqdm import tqdm

from database.models import ScryfallBulkImport, ScryfallCard, ScryfallCardFace

SCRYFALL_BULK_DATA_URL = "https://api.scryfall.com/bulk-data"
REQUEST_HEADERS = {
    "User-Agent": "mtg-scanner/0.1 (https://github.com/ljhaut)",
    "Accept": "application/json;q=0.9,*/*;q=0.8",
}


def _download_uri(metadata: dict[str, Any]) -> str:
    uri = metadata.get("jsonl_download_uri") or metadata.get("download_uri")
    if not isinstance(uri, str) or not uri:
        raise RuntimeError(
            "Scryfall default_cards metadata did not contain a download URI."
        )
    return uri


def _iter_downloaded_cards(metadata: dict[str, Any], download_path: Path):
    if metadata.get("jsonl_download_uri"):
        with gzip.open(download_path, "rt", encoding="utf-8") as source:
            for line in source:
                if line.strip():
                    yield json.loads(line)
        return

    with download_path.open("rb") as source:
        yield from ijson.items(source, "item", use_float=True)


async def download_default_cards() -> tuple[dict[str, Any], Path]:
    tqdm.write("Fetching Scryfall bulk-data metadata...")
    async with httpx.AsyncClient(headers=REQUEST_HEADERS, timeout=60) as client:
        response = await client.get(SCRYFALL_BULK_DATA_URL)
        response.raise_for_status()
        bulk_metadata = next(
            (
                item
                for item in response.json()["data"]
                if item["type"] == "default_cards"
            ),
            None,
        )
        if bulk_metadata is None:
            raise RuntimeError("Scryfall did not return default_cards bulk metadata.")

        download_uri = _download_uri(bulk_metadata)

        with tempfile.NamedTemporaryFile(
            prefix="scryfall-default-cards-",
            suffix=".jsonl.gz" if bulk_metadata.get("jsonl_download_uri") else ".json",
            delete=False,
        ) as destination:
            destination_path = Path(destination.name)
            try:
                async with client.stream("GET", download_uri) as download:
                    download.raise_for_status()
                    content_length = download.headers.get("content-length")
                    total_bytes = (
                        int(content_length)
                        if content_length is not None
                        else bulk_metadata.get("compressed_size")
                        or bulk_metadata.get("size")
                    )
                    with tqdm(
                        total=total_bytes,
                        desc="Downloading cards",
                        unit="B",
                        unit_scale=True,
                        unit_divisor=1024,
                        dynamic_ncols=True,
                    ) as progress:
                        async for chunk in download.aiter_bytes():
                            destination.write(chunk)
                            progress.update(len(chunk))
            except Exception:
                destination_path.unlink(missing_ok=True)
                raise

    return bulk_metadata, destination_path


def _uuid(value: str | None) -> UUID | None:
    return UUID(value) if value else None


def _date(value: str | None) -> date | None:
    return date.fromisoformat(value) if value else None


def _datetime(value: str | None) -> datetime | None:
    return datetime.fromisoformat(value.replace("Z", "+00:00")) if value else None


def _card_row(card: dict[str, Any], imported_at: datetime) -> dict[str, Any]:
    return {
        "id": _uuid(card["id"]),
        "oracle_id": _uuid(card.get("oracle_id")),
        "name": card["name"],
        "printed_name": card.get("printed_name"),
        "lang": card["lang"],
        "layout": card["layout"],
        "mana_cost": card.get("mana_cost"),
        "cmc": Decimal(str(card["cmc"])) if card.get("cmc") is not None else None,
        "type_line": card.get("type_line"),
        "oracle_text": card.get("oracle_text"),
        "power": card.get("power"),
        "toughness": card.get("toughness"),
        "loyalty": card.get("loyalty"),
        "colors": card.get("colors", []),
        "color_identity": card.get("color_identity", []),
        "keywords": card.get("keywords", []),
        "set_id": _uuid(card["set_id"]),
        "set_code": card["set"],
        "set_name": card["set_name"],
        "collector_number": card["collector_number"],
        "rarity": card["rarity"],
        "released_at": _date(card.get("released_at")),
        "artist": card.get("artist"),
        "image_uris": card.get("image_uris"),
        "card_faces": card.get("card_faces"),
        "legalities": card.get("legalities", {}),
        "games": card.get("games", []),
        "finishes": card.get("finishes", []),
        "prices": card.get("prices", {}),
        "purchase_uris": card.get("purchase_uris"),
        "raw_data": card,
        "imported_at": imported_at,
    }


def _face_rows(card: dict[str, Any]) -> list[dict[str, Any]]:
    return [
        {
            "card_id": _uuid(card["id"]),
            "face_index": face_index,
            "name": face["name"],
            "printed_name": face.get("printed_name"),
            "mana_cost": face.get("mana_cost"),
            "type_line": face.get("type_line"),
            "oracle_text": face.get("oracle_text"),
            "image_uris": face.get("image_uris"),
        }
        for face_index, face in enumerate(card.get("card_faces", []))
    ]


async def _upsert_batch(
    session: AsyncSession,
    cards: list[dict[str, Any]],
    faces: list[dict[str, Any]],
) -> None:
    statement = insert(ScryfallCard).values(cards)
    excluded = statement.excluded
    await session.execute(
        statement.on_conflict_do_update(
            index_elements=[ScryfallCard.id],
            set_={
                column.name: getattr(excluded, column.name)
                for column in ScryfallCard.__table__.columns
                if column.name != "id"
            },
        )
    )
    if faces:
        await session.execute(insert(ScryfallCardFace).values(faces))


async def import_default_cards(session: AsyncSession, batch_size: int = 500) -> int:
    metadata, download_path = await download_default_cards()
    imported_at = datetime.now(UTC)
    card_count = 0

    try:
        async with session.begin():
            await session.execute(delete(ScryfallCardFace))

            card_batch: list[dict[str, Any]] = []
            face_batch: list[dict[str, Any]] = []
            with tqdm(
                desc="Importing cards",
                unit="card",
                dynamic_ncols=True,
            ) as progress:
                for card in _iter_downloaded_cards(metadata, download_path):
                    card_batch.append(_card_row(card, imported_at))
                    face_batch.extend(_face_rows(card))
                    card_count += 1
                    progress.update()

                    if len(card_batch) >= batch_size:
                        await _upsert_batch(session, card_batch, face_batch)
                        card_batch = []
                        face_batch = []

                progress.set_description("Finalizing import")

                if card_batch:
                    await _upsert_batch(session, card_batch, face_batch)

                await session.execute(
                    delete(ScryfallCard).where(ScryfallCard.imported_at < imported_at)
                )
                session.add(
                    ScryfallBulkImport(
                        bulk_type="default_cards",
                        scryfall_updated_at=_datetime(metadata.get("updated_at")),
                        card_count=card_count,
                        download_uri=_download_uri(metadata),
                        succeeded=True,
                    )
                )
    finally:
        download_path.unlink(missing_ok=True)

    return card_count
