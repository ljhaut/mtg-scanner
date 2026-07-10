from fastapi import APIRouter, UploadFile

image_upload_router = APIRouter(prefix="/image-upload", tags=["Image Upload"])

@image_upload_router.post("")
async def upload_image(file: UploadFile):
    return {"filename": file.filename, "message": "Image uploaded successfully."}