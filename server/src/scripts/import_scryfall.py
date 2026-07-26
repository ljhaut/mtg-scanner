import asyncio
import logging

from dotenv import load_dotenv

from database.connection import engine, session_factory
from logging_config import configure_logging
from services.scryfall import import_default_cards

logger = logging.getLogger(__name__)


async def main() -> None:
    load_dotenv()
    configure_logging()
    try:
        async with session_factory() as session:
            count = await import_default_cards(session)
        logger.info("Imported %d Scryfall cards", count)
    finally:
        await engine.dispose()


if __name__ == "__main__":
    asyncio.run(main())
