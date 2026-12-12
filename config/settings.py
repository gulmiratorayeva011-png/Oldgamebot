"""Barcha sozlamalar muhit o'zgaruvchilaridan olinadi."""
import os
from dataclasses import dataclass
from datetime import datetime, timedelta, timezone


def load_dotenv(path: str = ".env") -> None:
    if not os.path.exists(path):
        return
    with open(path, encoding="utf-8") as fh:
        for line in fh:
            line = line.strip()
            if line and not line.startswith("#") and "=" in line:
                key, value = line.split("=", 1)
                os.environ.setdefault(key.strip(), value.strip().strip('"').strip("'"))


def async_dsn(url: str) -> str:
    """Railway bergan postgresql:// manzilini asyncpg formatiga o'tkazadi."""
    for prefix in ("postgresql+asyncpg://", "postgresql://", "postgres://"):
        if url.startswith(prefix):
            url = "postgresql+asyncpg://" + url[len(prefix):]
            break
    return url.replace("?sslmode=", "?ssl=")


@dataclass
class Settings:
    bot_token: str
    super_admin_id: int
    database_url: str
    webapp_url: str
    port: int
    run_bot: bool
    tz_offset: int

    def now(self) -> datetime:
        return datetime.now(timezone.utc)

    def today(self):
        return (self.now() + timedelta(hours=self.tz_offset)).date()


def load_settings() -> Settings:
    load_dotenv()
    env = os.environ
    missing = [k for k in ("BOT_TOKEN", "SUPER_ADMIN_ID", "DATABASE_URL") if not env.get(k)]
    if missing:
        raise SystemExit("Quyidagi o'zgaruvchilar kiritilmagan: " + ", ".join(missing))
    domain = env.get("RAILWAY_PUBLIC_DOMAIN", "")
    webapp = env.get("WEBAPP_URL") or (f"https://{domain}" if domain else "")
    if not webapp.startswith("https://"):
        raise SystemExit("WEBAPP_URL https:// bilan boshlanishi kerak (Railway'da domen yarating).")
    return Settings(
        bot_token=env["BOT_TOKEN"],
        super_admin_id=int(env["SUPER_ADMIN_ID"]),
        database_url=env["DATABASE_URL"],
        webapp_url=webapp.rstrip("/"),
        port=int(env.get("PORT", "8000")),
        run_bot=env.get("RUN_BOT", "1") == "1",
        tz_offset=int(env.get("TZ_OFFSET", "5")),
    )
