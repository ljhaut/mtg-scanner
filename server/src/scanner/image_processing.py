import base64
import logging
from io import BytesIO

import cv2
import numpy as np
import torch
from fastapi import UploadFile
from paddleocr import PaddleOCR
from PIL import Image, UnidentifiedImageError
from transformers import Sam3Model, Sam3Processor

logger = logging.getLogger(__name__)

RECTIFIED_CARD_SIZE = (630, 880)
ART_CROP_BOX = (0.07, 0.11, 0.93, 0.58)


def _ordered_box_points(points):
    points = np.asarray(points, dtype=np.float32)
    sums = points.sum(axis=1)
    differences = np.diff(points, axis=1).reshape(-1)
    return np.array(
        [
            points[np.argmin(sums)],
            points[np.argmin(differences)],
            points[np.argmax(sums)],
            points[np.argmax(differences)],
        ],
        dtype=np.float32,
    )


def rectify_card_from_mask(image, mask):
    """Perspective-correct a segmented card into a stable portrait image."""
    img = np.asarray(image.convert("RGB"))
    binary_mask = mask.cpu().numpy() if hasattr(mask, "cpu") else np.asarray(mask)
    binary_mask = (binary_mask > 0).astype(np.uint8)
    contours, _ = cv2.findContours(
        binary_mask, cv2.RETR_EXTERNAL, cv2.CHAIN_APPROX_SIMPLE
    )
    if not contours:
        return None

    contour = max(contours, key=cv2.contourArea)
    if cv2.contourArea(contour) < 100:
        return None

    source = _ordered_box_points(cv2.boxPoints(cv2.minAreaRect(contour)))
    width, height = RECTIFIED_CARD_SIZE
    destination = np.array(
        [[0, 0], [width - 1, 0], [width - 1, height - 1], [0, height - 1]],
        dtype=np.float32,
    )
    transform = cv2.getPerspectiveTransform(source, destination)
    rectified = cv2.warpPerspective(
        img, transform, (width, height), flags=cv2.INTER_CUBIC
    )
    return Image.fromarray(rectified)


def crop_art_region(card_image):
    width, height = card_image.size
    x1, y1, x2, y2 = ART_CROP_BOX
    return card_image.crop(
        (int(width * x1), int(height * y1), int(width * x2), int(height * y2))
    )


def roi_from_mask(image, mask, padding=16):
    img = np.asarray(image.convert("RGB"))

    m = mask.cpu().numpy() if hasattr(mask, "cpu") else np.asarray(mask)
    m = (m > 0).astype(np.uint8)

    ys, xs = np.where(m > 0)
    if len(xs) == 0:
        return None

    h, w = img.shape[:2]

    x1 = max(xs.min() - padding, 0)
    y1 = max(ys.min() - padding, 0)
    x2 = min(xs.max() + padding, w - 1)
    y2 = min(ys.max() + padding, h - 1)

    crop = img[y1 : y2 + 1, x1 : x2 + 1]
    crop_mask = m[y1 : y2 + 1, x1 : x2 + 1]

    return Image.fromarray(crop), crop_mask


def segmented_image_data_url(image, mask):
    roi_result = roi_from_mask(image, mask, padding=12)
    if roi_result is None:
        return None

    crop, crop_mask = roi_result
    segmented_crop = crop.convert("RGBA")
    segmented_crop.putalpha(Image.fromarray(crop_mask * 255))

    buffer = BytesIO()
    segmented_crop.save(buffer, format="WEBP", quality=85, method=4)
    encoded_image = base64.b64encode(buffer.getvalue()).decode("ascii")

    return f"data:image/webp;base64,{encoded_image}"


def enhance_roi_basic(pil_img, scale=3):
    img = np.asarray(pil_img.convert("RGB"))

    h, w = img.shape[:2]
    up = cv2.resize(img, (w * scale, h * scale), interpolation=cv2.INTER_CUBIC)

    up = cv2.fastNlMeansDenoisingColored(up, None, 3, 3, 7, 21)

    blur = cv2.GaussianBlur(up, (0, 0), sigmaX=1.0)
    sharp = cv2.addWeighted(up, 1.45, blur, -0.45, 0)

    return Image.fromarray(sharp)


def crop_name_area(card_roi):
    img = np.asarray(card_roi.convert("RGB"))
    h, w = img.shape[:2]

    # Rough MTG name/title area. Tune these numbers for your images.
    x1 = int(w * 0.08)
    x2 = int(w * 0.78)
    y1 = int(h * 0.04)
    y2 = int(h * 0.20)

    return Image.fromarray(img[y1:y2, x1:x2])


def read_card_name_from_roi(image, mask, ocr: PaddleOCR):
    roi_result = roi_from_mask(image, mask, padding=12)
    if roi_result is None:
        return None

    roi = roi_result[0] if isinstance(roi_result, tuple) else roi_result

    name_area = crop_name_area(roi)

    enhanced_name = enhance_roi_basic(name_area, scale=4)

    ocr_input = np.asarray(enhanced_name.convert("RGB"))
    result = ocr.ocr(ocr_input, cls=False)

    return result, roi, enhanced_name


def is_short_numeric_ocr_noise(text):
    text = text.strip()
    return text.isdigit() or (len(text) <= 4 and text[:1].isdigit())


def ocr_masks_for_image(image, results, ocr: PaddleOCR, min_score=0.5):
    image_ocr_results = []
    masks = results["masks"]

    for mask_index, mask in enumerate(masks):
        card_image = None
        rectified_image = None

        try:
            card_image = segmented_image_data_url(image, mask)
            rectified_image = rectify_card_from_mask(image, mask)
        except Exception:
            logger.exception(
                "Segmentation/rectification failed for mask %d", mask_index
            )

        if card_image is None and rectified_image is None:
            logger.warning("Skipping invalid crop for mask %d", mask_index)
            continue

        texts = []
        try:
            result, _, _ = read_card_name_from_roi(image, mask, ocr=ocr)
            if result and result[0]:
                for line in result[0]:
                    _, (text, score) = line
                    if not isinstance(text, str):
                        raise ValueError(f"Invalid OCR text type: {type(text)}")
                    confidence = float(score)
                    if not 0 <= confidence <= 1:
                        raise ValueError(f"Invalid OCR confidence: {confidence}")
                    if not is_short_numeric_ocr_noise(text):
                        texts.append({"text": text, "confidence": confidence})
        except Exception:
            logger.exception("OCR failed for mask %d", mask_index)
            texts = []

        best_text = " ".join(
            item["text"] for item in texts if item["confidence"] >= min_score
        )

        logger.debug("OCR result for mask %d: %s", mask_index, texts)

        image_ocr_results.append(
            {
                "mask_index": mask_index,
                "text": best_text,
                "texts": texts,
                "card_image": card_image,
                "_rectified_image": rectified_image,
            }
        )

    logger.debug(
        "Scan complete (masks=%d, results=%d)", len(masks), len(image_ocr_results)
    )
    return image_ocr_results


def detect_cards(
    source_image: UploadFile,
    device: str,
    model: Sam3Model,
    processor: Sam3Processor,
    ocr: PaddleOCR,
):
    try:
        source_image.file.seek(0)
        image = Image.open(source_image.file).convert("RGB")
    except UnidentifiedImageError as exc:
        raise ValueError("Invalid image file.") from exc

    inputs = processor(images=image, text="card", return_tensors="pt").to(device)

    with torch.no_grad():
        outputs = model(**inputs)

    results = processor.post_process_instance_segmentation(
        outputs,
        threshold=0.5,
        mask_threshold=0.5,
        target_sizes=inputs.get("original_sizes").tolist(),
    )[0]

    image_ocr_results = ocr_masks_for_image(image, results, ocr=ocr)

    return image_ocr_results
