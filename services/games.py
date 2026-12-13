"""O'yin seanslari va server tomonida tekshiriladigan mukofot."""
import asyncio
import json
import logging
import secrets
import shutil
from pathlib import Path

from services import wallet
from services.errors import AppError

log = logging.getLogger("games")
VERIFY_JS = str(Path(__file__).resolve().parent.parent / "games" / "verify.js")
TPS = 60
_slots = asyncio.Semaphore(4)


async def replay(payload: dict) -> dict:
    node = shutil.which("node")
    if not node:
        raise AppError("Serverda tekshiruv moduli topilmadi.", 500)
    async with _slots:
        proc = await asyncio.create_subprocess_exec(
            node, "--max-old-space-size=128", VERIFY_JS,
            stdin=asyncio.subprocess.PIPE, stdout=asyncio.subprocess.PIPE, stderr=asyncio.subprocess.PIPE)
        try:
            out, err = await asyncio.wait_for(proc.communicate(json.dumps(payload).encode()), timeout=20)
        except asyncio.TimeoutError:
            proc.kill()
            await proc.communicate()
            raise AppError("Tekshiruv vaqti tugadi.", 500) from None
    if proc.returncode != 0:
        log.warning("replay rejected: %s", err.decode()[:200])
        raise AppError("Natija tekshiruvdan o'tmadi.")
    return json.loads(out)


async def catalog(db, settings, user_id: int, chat: bool = True) -> list[dict]:
    """chat=False - faqat Mini App'da o'ynaladiganlar."""
    rows = await db.all(
        "SELECT g.slug, g.title, g.icon, g.unit_size, g.unit_reward, g.daily_limit, g.chat, "
        "CAST(COALESCE((SELECT MAX(score) FROM scores s WHERE s.game = g.slug AND s.user_id = :u1), 0) AS INT) AS best, "
        "CAST(COALESCE((SELECT SUM(reward) FROM scores s WHERE s.game = g.slug AND s.user_id = :u2 "
        "AND s.day = :day), 0) AS INT) AS today "
        "FROM games g WHERE g.enabled ORDER BY g.position",
        u1=user_id, u2=user_id, day=settings.today())
    return [r for r in rows if chat or not r["chat"]]


async def history(db, user_id: int, game: str) -> list[dict]:
    return await db.all(
        "SELECT score, reward, created_at FROM scores WHERE user_id = :u AND game = :g ORDER BY id DESC LIMIT 20",
        u=user_id, g=game)


async def start(db, settings, user_id: int, game: str) -> dict:
    if not await db.one("SELECT slug FROM games WHERE slug = :g AND enabled", g=game):
        raise AppError("Bu o'yin hozircha o'chirilgan.", 404)
    await wallet.lock_user(db, user_id)
    # Bir vaqtda faqat bitta ochiq seans: parallel "o'ynab" achko yig'ib bo'lmaydi.
    await db.all("UPDATE game_sessions SET status = 'expired' WHERE user_id = :u AND status = 'started'", u=user_id)
    session_id, seed = secrets.token_hex(16), secrets.randbelow(2**31)
    await db.all("INSERT INTO game_sessions (id, user_id, game, seed, started_at) VALUES (:i, :u, :g, :s, :t)",
                 i=session_id, u=user_id, g=game, s=seed, t=settings.now())
    return {"session": session_id, "seed": seed}


async def finish(database, settings, user_id: int, session_id: str, ticks: int, inputs: list) -> dict:
    async with database.tx() as db:
        session = await db.one("SELECT * FROM game_sessions WHERE id = :i AND user_id = :u",
                               i=session_id, u=user_id)
    if not session:
        raise AppError("Seans topilmadi.", 404)
    if session["status"] != "started":
        raise AppError("Bu seans allaqachon yakunlangan.", 409)
    if not isinstance(ticks, int) or not isinstance(inputs, list):
        raise AppError("Noto'g'ri ma'lumot.")
    # O'yin haqiqiy vaqtdan tez o'ynalgan bo'lishi mumkin emas.
    elapsed = (settings.now() - session["started_at"]).total_seconds()
    if ticks > (elapsed + 3) * TPS:
        raise AppError("Natija tekshiruvdan o'tmadi (vaqt mos emas).")
    result = await replay({"game": session["game"], "seed": session["seed"], "ticks": ticks, "inputs": inputs})
    return await award(database, settings, user_id, session, result["score"])


async def award(database, settings, user_id: int, session: dict, score: int) -> dict:
    """Seansni bir marta yopadi va serverda hisoblangan natija uchun mukofot beradi."""
    session_id = session["id"]
    async with database.tx() as db:
        await wallet.lock_user(db, user_id)
        claimed = await db.one(
            "UPDATE game_sessions SET status = 'finished', finished_at = :t WHERE id = :i AND status = 'started' "
            "RETURNING id", t=settings.now(), i=session_id)
        if not claimed:
            raise AppError("Bu seans allaqachon yakunlangan.", 409)
        game = await db.one("SELECT * FROM games WHERE slug = :g", g=session["game"])
        today = settings.today()
        used = await db.one("SELECT CAST(COALESCE(SUM(reward), 0) AS INT) AS s FROM scores "
                            "WHERE user_id = :u AND game = :g AND day = :d", u=user_id, g=game["slug"], d=today)
        earned = score // game["unit_size"] * game["unit_reward"]
        reward = max(0, min(earned, game["daily_limit"] - used["s"]))
        await db.all("INSERT INTO scores (session_id, user_id, game, score, reward, day) "
                     "VALUES (:sid, :u, :g, :score, :reward, :d)",
                     sid=session_id, u=user_id, g=game["slug"], score=score, reward=reward, d=today)
        if reward:
            balance = await wallet.change_balance(db, user_id, reward, "game", f"game:{session_id}", game["title"])
        else:
            balance = (await wallet.lock_user(db, user_id))["balance"]
        best = await db.one("SELECT MAX(score) AS m FROM scores WHERE user_id = :u AND game = :g",
                            u=user_id, g=game["slug"])
    return {"score": score, "reward": reward, "balance": balance, "best": best["m"],
            "limit_reached": reward < earned}
