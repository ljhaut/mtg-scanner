import asyncio

from database.connection import engine, session_factory
from services.scryfall import import_default_cards


async def main() -> None:
    try:
        async with session_factory() as session:
            count = await import_default_cards(session)
        print(f"Imported {count} Scryfall cards.")
    finally:
        await engine.dispose()


if __name__ == "__main__":
    asyncio.run(main())
