import argparse
import asyncio
import logging
from pathlib import Path

import torch
from dotenv import load_dotenv

from database.connection import engine, session_factory
from logging_config import configure_logging
from services.ai import VisualEmbeddingModel
from services.visual_index import build_visual_index

logger = logging.getLogger(__name__)


def parse_args() -> argparse.Namespace:
    parser = argparse.ArgumentParser(description="Build the Scryfall visual index.")
    parser.add_argument("--cache-dir", type=Path, default=Path(".cache/visual-index"))
    parser.add_argument("--batch-size", type=int, default=32)
    parser.add_argument("--concurrency", type=int, default=8)
    return parser.parse_args()


async def main() -> None:
    load_dotenv()
    configure_logging()
    args = parse_args()
    device = "cuda" if torch.cuda.is_available() else "cpu"
    model = VisualEmbeddingModel(device=device)
    try:
        async with session_factory() as session:
            indexed, failed = await build_visual_index(
                session,
                model,
                cache_dir=args.cache_dir,
                batch_size=args.batch_size,
                concurrency=args.concurrency,
            )
        logger.info("Visual index complete (indexed=%d, failed=%d)", indexed, failed)
    finally:
        await engine.dispose()


if __name__ == "__main__":
    asyncio.run(main())
