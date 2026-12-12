"""Achko hisobi. Balans faqat shu yerda o'zgaradi."""
from services.errors import AppError


async def lock_user(db, user_id: int) -> dict:
    user = await db.one("SELECT * FROM users WHERE id = :id FOR UPDATE", id=user_id)
    if not user:
        raise AppError("Foydalanuvchi topilmadi.", 404)
    return user


async def change_balance(db, user_id: int, amount: int, kind: str, key: str,
                         note: str = "", actor: int | None = None) -> int:
    """Atomik va takrorlanmas: bir xil `key` ikkinchi marta balansni o'zgartirmaydi."""
    user = await lock_user(db, user_id)
    if await db.one("SELECT id FROM transactions WHERE idem_key = :key", key=key):
        return user["balance"]
    balance = user["balance"] + amount
    if balance < 0:
        raise AppError("Achko yetarli emas.")
    await db.all("UPDATE users SET balance = :balance WHERE id = :id", balance=balance, id=user_id)
    await db.all(
        "INSERT INTO transactions (user_id, amount, balance_after, kind, note, idem_key, actor_id) "
        "VALUES (:uid, :amount, :after, :kind, :note, :key, :actor)",
        uid=user_id, amount=amount, after=balance, kind=kind, note=note[:300], key=key, actor=actor)
    return balance


async def history(db, user_id: int, limit: int = 30) -> list[dict]:
    return await db.all(
        "SELECT amount, balance_after, kind, note, created_at FROM transactions "
        "WHERE user_id = :uid ORDER BY id DESC LIMIT :lim", uid=user_id, lim=limit)
