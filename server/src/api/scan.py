import logging
from typing import Annotated

from fastapi import APIRouter, File, HTTPException, Request, UploadFile
from sqlalchemy.ext.asyncio import AsyncSession

from database.connection import DatabaseDep
from repositories.cards import (
    find_card_candidates_by_ids,
    find_scan_card_candidates,
    find_visual_index_entries,
    load_global_art_index_entries,
)
from scanner.image_processing import detect_cards
from schemas.scan import ScanResponse
from services.ai import AIModels, AIModelsDep
from services.scan_work import run_scan_work
from services.visual_matching import rank_visual_candidates

logger = logging.getLogger(__name__)

scan_router = APIRouter(prefix="/image-upload", tags=["Image Upload"])

ALLOWED_CONTENT_TYPES = ["image/jpeg", "image/png", "image/webp"]

MAX_FILE_SIZE = 10 * 1024 * 1024  # 10 MB


@scan_router.post(
    "",
    response_model=ScanResponse,
    response_model_exclude_none=True,
)
async def upload_image(
    request: Request,
    models: AIModelsDep,
    db: DatabaseDep,
    file: Annotated[UploadFile, File(...)],
) -> ScanResponse:

    if file.content_type not in ALLOWED_CONTENT_TYPES:
        raise HTTPException(
            status_code=415, detail="Only JPEG, PNG, and WebP images are allowed."
        )

    contents = await file.read(MAX_FILE_SIZE + 1)

    if len(contents) > MAX_FILE_SIZE:
        raise HTTPException(
            status_code=413, detail="File size exceeds the maximum limit of 10 MB."
        )

    logger.debug(
        "Received image upload: filename=%s, content_type=%s, size=%d bytes",
        file.filename,
        file.content_type,
        len(contents),
    )

    async with models.scan_lock:
        return await process_scan(file, request.app.state.device, models, db)


async def process_scan(
    file: UploadFile,
    device: str,
    models: AIModels,
    db: AsyncSession,
) -> ScanResponse:
    try:
        image_ocr_results = await run_scan_work(
            detect_cards,
            file,
            device=device,
            model=models.sam3_model,
            processor=models.sam3_processor,
            ocr=models.ocr,
        )
    except ValueError as exc:
        raise HTTPException(status_code=400, detail=str(exc)) from exc

    for result in image_ocr_results:
        recognized_name = result["text"].strip()
        rectified_image = result.pop("_rectified_image", None)
        matches = (
            await find_scan_card_candidates(db, recognized_name)
            if recognized_name
            else []
        )
        result["recognition_status"] = "visual_index_unavailable"
        result["suggested_printing_id"] = None
        result["recognition_source"] = "none"

        if rectified_image is not None and models.visual_model is not None:
            try:
                query_art, query_full_card = await run_scan_work(
                    models.visual_model.embed_card, rectified_image
                )
                ocr_matches_found = bool(matches)
                if not models.global_visual_index.is_loaded:
                    global_entries = await load_global_art_index_entries(db)
                    await run_scan_work(models.global_visual_index.load, global_entries)
                    logger.info(
                        "Loaded %d artwork embeddings for global search",
                        len(models.global_visual_index.card_ids),
                    )
                global_card_ids = await run_scan_work(
                    models.global_visual_index.search, query_art
                )
                existing_ids = {match["id"] for match in matches}
                missing_global_ids = [
                    card_id
                    for card_id in global_card_ids
                    if card_id not in existing_ids
                ]
                matches.extend(
                    await find_card_candidates_by_ids(db, missing_global_ids)
                )
                if matches:
                    result["recognition_source"] = (
                        "title_and_visual" if ocr_matches_found else "global_visual"
                    )

                index_entries = await find_visual_index_entries(
                    db, [match["id"] for match in matches]
                )
                matches, status, suggested_id = await run_scan_work(
                    rank_visual_candidates,
                    matches,
                    index_entries,
                    query_art,
                    query_full_card,
                )
                result["recognition_status"] = status
                result["suggested_printing_id"] = suggested_id
            except Exception:
                logger.exception(
                    "Visual recognition failed for mask %d", result["mask_index"]
                )

        for match in matches:
            match.setdefault("name_score", float(match["score"]))
            match.setdefault("art_score", None)
            match.setdefault("full_card_score", None)
            match.setdefault("visual_score", None)
        if result["suggested_printing_id"] is None and matches:
            result["suggested_printing_id"] = matches[0]["id"]
        result["matches"] = matches

    return ScanResponse(results=image_ocr_results)
