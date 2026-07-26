import asyncio
import logging
from typing import Annotated

import numpy as np
import torch
from fastapi import Depends, Request
from paddleocr import PaddleOCR
from PIL import Image
from transformers import AutoImageProcessor, AutoModel, Sam3Model, Sam3Processor

from scanner.image_processing import crop_art_region
from services.visual_matching import GlobalVisualSearchIndex

logger = logging.getLogger(__name__)

DINO_MODEL_NAME = "facebook/dinov2-small"


def load_sam3_model(device: str):
    logger.info("Loading SAM3 model")

    model = Sam3Model.from_pretrained("facebook/sam3").to(device)
    processor = Sam3Processor.from_pretrained("facebook/sam3")

    logger.info("SAM3 model loaded")
    return model, processor


def load_paddleocr_model():
    logger.info("Loading PaddleOCR model")
    ocr = PaddleOCR(
        lang="en",
        device="cpu",
        use_doc_orientation_classify=False,
        use_doc_unwarping=False,
        use_textline_orientation=False,
        enable_hpi=False,
        show_log=False,
    )
    logger.info("PaddleOCR model loaded")
    return ocr


class VisualEmbeddingModel:
    def __init__(self, device: str, model_name: str = DINO_MODEL_NAME):
        logger.info("Loading visual embedding model %s", model_name)
        self.device = device
        self.model_name = model_name
        self.processor = AutoImageProcessor.from_pretrained(model_name)
        self.model = AutoModel.from_pretrained(model_name).to(device).eval()
        logger.info("Visual embedding model loaded")

    def embed(self, images: list[Image.Image]) -> np.ndarray:
        if not images:
            return np.empty((0, 0), dtype=np.float32)
        inputs = self.processor(images=images, return_tensors="pt").to(self.device)
        with torch.no_grad():
            outputs = self.model(**inputs)
        embeddings = outputs.last_hidden_state[:, 0]
        embeddings = torch.nn.functional.normalize(embeddings, dim=1)
        return embeddings.cpu().numpy().astype(np.float32)

    def embed_card(self, card_image: Image.Image) -> tuple[np.ndarray, np.ndarray]:
        embeddings = self.embed([crop_art_region(card_image), card_image])
        return embeddings[0], embeddings[1]


class AIModels:
    def __init__(self, device: str):
        self.sam3_model, self.sam3_processor = load_sam3_model(device)
        self.ocr = load_paddleocr_model()
        try:
            self.visual_model = VisualEmbeddingModel(device=device)
        except Exception:
            logger.exception(
                "Visual embedding model is unavailable; scans will use OCR only"
            )
            self.visual_model = None
        self.global_visual_index = GlobalVisualSearchIndex()
        self.global_visual_index_lock = asyncio.Lock()


def get_ai_models(request: Request) -> AIModels:
    return request.app.state.ai_models


AIModelsDep = Annotated[AIModels, Depends(get_ai_models)]
