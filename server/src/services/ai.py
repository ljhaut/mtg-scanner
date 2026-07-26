import logging
from typing import Annotated

from fastapi import Depends, Request
from paddleocr import PaddleOCR
from transformers import Sam3Model, Sam3Processor

logger = logging.getLogger(__name__)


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


class AIModels:
    def __init__(self, device: str):
        self.sam3_model, self.sam3_processor = load_sam3_model(device)
        self.ocr = load_paddleocr_model()


def get_ai_models(request: Request) -> AIModels:
    return request.app.state.ai_models


AIModelsDep = Annotated[AIModels, Depends(get_ai_models)]
