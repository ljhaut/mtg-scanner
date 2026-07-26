# Logging must be configured before importing noisy ML dependencies.
# ruff: noqa: E402

import logging
from contextlib import asynccontextmanager

from dotenv import load_dotenv

from logging_config import configure_logging

load_dotenv()
configure_logging()

import torch
from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware

from api.cards import cards_router
from api.scan import scan_router
from config import settings
from database.connection import engine
from middleware.request_logging import log_request
from services.ai import AIModels

logger = logging.getLogger(__name__)


@asynccontextmanager
async def lifespan(app: FastAPI):
    logger.info(
        "Starting %s v%s at http://%s:%d",
        app.title,
        app.version,
        settings.server_host,
        settings.server_port,
    )

    device = "cuda" if torch.cuda.is_available() else "cpu"
    logger.info("Initializing server (device=%s)", device)

    app.state.device = device
    app.state.ai_models = AIModels(device=device)
    logger.info("Server ready")

    yield

    await engine.dispose()
    logger.info("Server stopped")


app = FastAPI(lifespan=lifespan)
app.middleware("http")(log_request)

app.add_middleware(
    CORSMiddleware,
    allow_origins=["http://localhost:5173"],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

app.include_router(scan_router)
app.include_router(cards_router)

if __name__ == "__main__":
    import uvicorn

    uvicorn.run(
        "main:app",
        host=settings.server_host,
        port=settings.server_port,
        access_log=False,
        log_config=None,
    )
