"""Ishlatish: python -m database.restore backup.json.gz"""
import asyncio
import os
import sys

from config.settings import load_dotenv
from database.engine import Database
from services import backup


async def main(path: str) -> None:
    load_dotenv()
    database = Database(os.environ["DATABASE_URL"])
    with open(path, "rb") as fh:
        await backup.restore(database, fh.read())
    await database.close()
    print("Tiklandi.")


if __name__ == "__main__":
    asyncio.run(main(sys.argv[1]))
