"""Ishga tushirish nuqtasi: FastAPI + Telegram bot bitta jarayonda."""
import logging
import os

import uvicorn

from config.settings import load_dotenv

if __name__ == "__main__":
    load_dotenv()
    logging.basicConfig(level=logging.INFO, format="%(asctime)s %(levelname)s %(name)s: %(message)s")
    uvicorn.run("backend.app:app", host="0.0.0.0", port=int(os.environ.get("PORT", "8000")),
                workers=1, log_config=None)
