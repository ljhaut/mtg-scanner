import os

import torch
from fastapi import Depends, Request
from huggingface_hub import login
from paddleocr import PaddleOCR
from transformers import Sam3Model, Sam3Processor
from typing_extensions import Annotated


def load_sam3_model(device: str):
    login(token=os.environ.get("HF_TOKEN"))
    print("Logged in to Hugging Face Hub.")
    
    print(f"Loading SAM3 model...")

    model = Sam3Model.from_pretrained("facebook/sam3").to(device)
    processor = Sam3Processor.from_pretrained("facebook/sam3")

    print("SAM3 model loaded successfully.")
    return model, processor

def load_paddleocr_model():
    print("Loading PaddleOCR model...")
    ocr = PaddleOCR(
        lang="en",
        device="cpu",
        use_doc_orientation_classify=False,
        use_doc_unwarping=False,
        use_textline_orientation=False,
        enable_hpi=False,
    )
    print("PaddleOCR model loaded successfully.")
    return ocr

class AIModels:
    def __init__(self, device: str):
        self.sam3_model, self.sam3_processor = load_sam3_model(device)
        self.ocr = load_paddleocr_model()

def get_ai_models(request: Request) -> AIModels:
    return request.app.state.ai_models

AIModelsDep = Annotated[AIModels, Depends(get_ai_models)]