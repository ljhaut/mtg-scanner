import logging
from typing import Annotated

from database.connection import DatabaseDep
from fastapi import APIRouter, File, HTTPException, Request, UploadFile
from repositories.cards import find_card_candidates
from scanner.image_processing import detect_cards
from schemas.scan import ScanResponse
from services.ai import AIModelsDep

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

    try:
        image_ocr_results = detect_cards(
            file,
            device=request.app.state.device,
            model=models.sam3_model,
            processor=models.sam3_processor,
            ocr=models.ocr,
        )
    except ValueError as exc:
        raise HTTPException(status_code=400, detail=str(exc)) from exc

    for result in image_ocr_results:
        recognized_name = result["text"].strip()
        result["matches"] = (
            await find_card_candidates(db, recognized_name) if recognized_name else []
        )

    return ScanResponse(results=image_ocr_results)
