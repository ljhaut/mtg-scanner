from typing import Annotated

from fastapi import APIRouter, File, HTTPException, Request, UploadFile
from scanner.image_processing import detect_cards
from services.ai import AIModelsDep

scan_router = APIRouter(prefix="/image-upload", tags=["Image Upload"])

ALLOWED_CONTENT_TYPES = ["image/jpeg", "image/png", "image/webp"]

MAX_FILE_SIZE = 10 * 1024 * 1024  # 10 MB

@scan_router.post("")
async def upload_image(request: Request, models: AIModelsDep, file: Annotated[UploadFile, File(...)]):
    if file.content_type not in ALLOWED_CONTENT_TYPES:
        raise HTTPException(status_code=415, detail="Only JPEG, PNG, and WebP images are allowed.")
    
    contents = await file.read(MAX_FILE_SIZE + 1)

    if len(contents) > MAX_FILE_SIZE:
        raise HTTPException(status_code=413, detail="File size exceeds the maximum limit of 10 MB.")
    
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

    return {"results": image_ocr_results}
