"""Ommaviy xabar: fonda, Telegram limitiga rioya qilib yuboriladi; qayta ishga tushsa davom etadi."""
import asyncio
import logging

from services.errors import AppError

log = logging.getLogger("broadcast")


async def create(db, admin_id: int, data: dict) -> dict:
    body = str(data.get("body", "")).strip()
    photo = str(data.get("photo", "")).strip()
    text_, url = str(data.get("button_text", "")).strip(), str(data.get("button_url", "")).strip()
    if not body or len(body) > (1024 if photo else 4096):
        raise AppError("Matn bo'sh yoki juda uzun (rasm bilan 1024, rasmsiz 4096 belgi).")
    if bool(text_) != bool(url) or (url and not url.startswith(("https://", "http://", "tg://"))):
        raise AppError("Tugma uchun matn va to'g'ri havola birga kiritilsin.")
    total = await db.one("SELECT COUNT(*) AS c FROM users WHERE is_blocked = FALSE")
    return await db.one(
        "INSERT INTO broadcasts (body, photo, button_text, button_url, total, created_by) "
        "VALUES (:b, :p, :t, :u, :n, :a) RETURNING *",
        b=body, p=photo, t=text_[:64], u=url, n=total["c"], a=admin_id)


async def run(database, telegram, broadcast_id: int, delay: float = 0.05) -> None:
    while True:
        async with database.tx() as db:
            item = await db.one("SELECT * FROM broadcasts WHERE id = :i", i=broadcast_id)
            if not item or item["status"] != "sending":
                return
            batch = await db.all("SELECT id FROM users WHERE id > :last AND is_blocked = FALSE ORDER BY id LIMIT 25",
                                 last=item["last_user_id"])
            if not batch:
                await db.all("UPDATE broadcasts SET status = 'done' WHERE id = :i", i=broadcast_id)
                return
        for row in batch:
            ok = await telegram.send(row["id"], item["body"], photo=item["photo"],
                                     button_text=item["button_text"], button_url=item["button_url"], html=False)
            async with database.tx() as db:
                await db.all("UPDATE broadcasts SET sent = sent + :s, failed = failed + :f, last_user_id = :u "
                             "WHERE id = :i", s=int(ok), f=int(not ok), u=row["id"], i=broadcast_id)
            await asyncio.sleep(delay)


async def resume_all(database, telegram, spawn) -> None:
    async with database.tx() as db:
        rows = await db.all("SELECT id FROM broadcasts WHERE status = 'sending'")
    for row in rows:
        spawn(run(database, telegram, row["id"]))
