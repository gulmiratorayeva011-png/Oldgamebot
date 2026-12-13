"""FastAPI ilovasi: API, statik sahifalar, healthcheck va bot bitta jarayonda."""
import asyncio
import json
import logging
from contextlib import asynccontextmanager
from pathlib import Path

from fastapi import FastAPI, Request
from fastapi.responses import JSONResponse, RedirectResponse, Response
from fastapi.staticfiles import StaticFiles

from backend import api
from backend.jsonutil import dumps
from bot.main import create_bot, run_polling
from bot.telegram import Telegram
from config.settings import load_settings
from database.engine import Database
from services import backup, broadcast
from services.security import RateLimiter

log = logging.getLogger("app")
ROOT = Path(__file__).resolve().parent.parent
MAX_BODY = 1_200_000


async def daily_backup(ctx: api.Context) -> None:
    """Har 24 soatda Super Adminga baza nusxasini yuboradi."""
    while True:
        await asyncio.sleep(86400)
        try:
            blob = await backup.dump(ctx.database)
            await ctx.telegram.send_file(ctx.settings.super_admin_id, f"backup-{ctx.settings.today()}.json.gz", blob)
        except Exception:
            log.exception("Kunlik backup xatosi")


@asynccontextmanager
async def lifespan(app: FastAPI):
    settings = load_settings()
    database = Database(settings.database_url)
    bot = create_bot(settings)
    telegram = Telegram(bot)
    telegram.webapp_url = settings.webapp_url
    telegram.bot_username = (await bot.get_me()).username
    ctx = api.Context(database, settings, telegram, RateLimiter(120, 60))
    app.state.ctx = ctx
    if settings.run_bot:
        ctx.spawn(run_polling(bot, database, settings, telegram))
    ctx.spawn(daily_backup(ctx))
    await broadcast.resume_all(database, telegram, ctx.spawn)
    log.info("Ishga tushdi: @%s", telegram.bot_username)
    try:
        yield
    finally:
        for task in list(ctx.tasks):
            task.cancel()
        await asyncio.gather(*ctx.tasks, return_exceptions=True)
        await bot.session.close()
        await database.close()


app = FastAPI(lifespan=lifespan, docs_url=None, redoc_url=None, openapi_url=None)


@app.middleware("http")
async def no_stale_cache(request: Request, call_next):
    response = await call_next(request)
    if not request.url.path.startswith("/api/"):
        response.headers["Cache-Control"] = "no-cache"
    return response


@app.get("/health")
async def health(request: Request):
    try:
        async with request.app.state.ctx.database.tx() as db:
            await db.one("SELECT 1 AS ok")
    except Exception:
        log.exception("healthcheck")
        return JSONResponse({"status": "error"}, status_code=503)
    return {"status": "ok"}


@app.api_route("/api/{path:path}", methods=["GET", "POST", "DELETE"])
async def api_entry(path: str, request: Request):
    raw = b""
    async for chunk in request.stream():
        raw += chunk
        if len(raw) > MAX_BODY:
            return JSONResponse({"error": "So'rov juda katta."}, status_code=413)
    try:
        body = json.loads(raw) if raw else {}
        if not isinstance(body, dict):
            raise ValueError
    except (ValueError, RecursionError):
        return JSONResponse({"error": "Noto'g'ri JSON."}, status_code=400)
    status, result = await api.dispatch(request.app.state.ctx, request.method, f"/api/{path}",
                                        {k.lower(): v for k, v in request.headers.items()},
                                        body, dict(request.query_params))
    return Response(dumps(result), status_code=status, media_type="application/json",
                    headers={"Cache-Control": "no-store"})


@app.get("/")
async def root(request: Request):
    query = f"?{request.url.query}" if request.url.query else ""
    return RedirectResponse(f"/app/{query}")


app.mount("/app", StaticFiles(directory=ROOT / "miniapp", html=True), name="miniapp")
app.mount("/admin", StaticFiles(directory=ROOT / "admin", html=True), name="admin")
app.mount("/games", StaticFiles(directory=ROOT / "games" / "engines"), name="games")
