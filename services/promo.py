import re
from datetime import datetime, timezone

from services import wallet
from services.errors import AppError

CODE = re.compile(r"[A-Z0-9_]{3,32}")


async def redeem(db, settings, user_id: int, code) -> dict:
    code = str(code or "").strip().upper()
    await wallet.lock_user(db, user_id)
    promo = await db.one("SELECT * FROM promocodes WHERE code = :c AND deleted = FALSE FOR UPDATE", c=code)
    if not promo or not promo["active"]:
        raise AppError("Promokod topilmadi.")
    if promo["expires_at"] and promo["expires_at"] <= settings.now():
        raise AppError("Promokod muddati tugagan.")
    if await db.one("SELECT 1 AS x FROM promocode_uses WHERE promo_id = :p AND user_id = :u",
                    p=promo["id"], u=user_id):
        raise AppError("Siz bu promokodni ishlatgansiz.")
    if promo["used"] >= promo["max_uses"]:
        raise AppError("Promokod limiti tugagan.")
    await db.all("INSERT INTO promocode_uses (promo_id, user_id) VALUES (:p, :u)", p=promo["id"], u=user_id)
    await db.all("UPDATE promocodes SET used = used + 1 WHERE id = :p", p=promo["id"])
    balance = await wallet.change_balance(db, user_id, promo["reward"], "promo",
                                          f"promo:{promo['id']}:{user_id}", f"Promokod {code}")
    return {"reward": promo["reward"], "balance": balance}


def _fields(data: dict) -> dict:
    code = str(data.get("code", "")).strip().upper()
    if not CODE.fullmatch(code):
        raise AppError("Kod 3-32 ta lotin harfi, raqam yoki _ bo'lsin.")
    try:
        reward, max_uses = int(data["reward"]), int(data["max_uses"])
        expires = None
        if data.get("expires_at"):
            expires = datetime.fromisoformat(str(data["expires_at"]).replace("Z", "+00:00"))
            if expires.tzinfo is None:
                expires = expires.replace(tzinfo=timezone.utc)
    except (KeyError, ValueError, TypeError) as exc:
        raise AppError("Mukofot, limit yoki muddat noto'g'ri.") from exc
    if not (0 < reward <= 10_000_000 and 0 < max_uses <= 10_000_000):
        raise AppError("Mukofot va limit musbat son bo'lsin.")
    return dict(code=code, reward=reward, max_uses=max_uses, expires=expires,
                active=bool(data.get("active", True)))


async def save(db, data: dict, promo_id: int | None = None) -> dict:
    values = _fields(data)
    clash = await db.one("SELECT id FROM promocodes WHERE code = :c", c=values["code"])
    if clash and clash["id"] != promo_id:
        raise AppError("Bu kod avval ishlatilgan.")
    if promo_id is None:
        return await db.one(
            "INSERT INTO promocodes (code, reward, max_uses, expires_at, active) "
            "VALUES (:code, :reward, :max_uses, :expires, :active) RETURNING *", **values)
    row = await db.one(
        "UPDATE promocodes SET code = :code, reward = :reward, max_uses = :max_uses, expires_at = :expires, "
        "active = :active WHERE id = :id AND deleted = FALSE RETURNING *", id=promo_id, **values)
    if not row:
        raise AppError("Promokod topilmadi.", 404)
    return row


async def delete(db, promo_id: int) -> None:
    await db.all("UPDATE promocodes SET deleted = TRUE, active = FALSE WHERE id = :i", i=promo_id)


async def listing(db) -> list[dict]:
    return await db.all(
        "SELECT p.*, CAST(p.used AS BIGINT) * p.reward AS given FROM promocodes p "
        "WHERE p.deleted = FALSE ORDER BY p.id DESC LIMIT 200")
