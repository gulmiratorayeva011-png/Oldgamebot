"""Ishga tushishdan oldin Railway o'zgaruvchilarini tekshiradi."""
import os
import sys

from config.settings import load_dotenv


def problems(env) -> list[str]:
    found = []
    if ":" not in env.get("BOT_TOKEN", ""):
        found.append("BOT_TOKEN kiritilmagan yoki noto'g'ri (@BotFather bergan token).")
    if not env.get("SUPER_ADMIN_ID", "").strip().isdigit():
        found.append("SUPER_ADMIN_ID faqat raqam bo'lishi kerak (@userinfobot).")
    if not env.get("DATABASE_URL", "").startswith(("postgresql", "postgres://")):
        found.append("DATABASE_URL yo'q. Railway'da PostgreSQL qo'shing va ${{Postgres.DATABASE_URL}} yozing.")
    webapp = env.get("WEBAPP_URL", "")
    if webapp and not webapp.startswith("https://"):
        found.append("WEBAPP_URL https:// bilan boshlanishi kerak.")
    if not webapp and not env.get("RAILWAY_PUBLIC_DOMAIN"):
        found.append("Domen yo'q: Settings > Networking > Generate Domain, keyin Redeploy.")
    return found


if __name__ == "__main__":
    load_dotenv()
    found = problems(os.environ)
    for line in found:
        print("XATO:", line, flush=True)
    sys.exit(1 if found else 0)
