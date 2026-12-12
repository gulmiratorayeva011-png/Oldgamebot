"""Stars va Premium buyurtmalari."""
import re

from services import wallet
from services.errors import AppError

STARS_RATE = 5000
STARS_PACKS = (50, 100, 200, 300, 500, 1000)
PREMIUM_PRICE = 1_500_000
USERNAME = re.compile(r"[A-Za-z][A-Za-z0-9_]{3,31}")
STATUSES = {"pending": "Kutilmoqda", "processing": "Bajarilmoqda", "done": "Bajarildi", "cancelled": "Bekor qilindi"}
TRANSITIONS = {"pending": {"processing", "done", "cancelled"}, "processing": {"done", "cancelled"}}


def products() -> dict:
    return {"stars": [{"stars": s, "price": s * STARS_RATE} for s in STARS_PACKS],
            "premium": {"months": 1, "price": PREMIUM_PRICE}}


def title(order: dict) -> str:
    return f"{order['stars']} Stars" if order["kind"] == "stars" else "1 oylik Telegram Premium"


async def create(db, user_id: int, kind: str, stars, username, request_id) -> dict:
    username = str(username or "").strip().lstrip("@")
    if not USERNAME.fullmatch(username):
        raise AppError("Username noto'g'ri. Masalan: @foydalanuvchi")
    if not isinstance(request_id, str) or not 8 <= len(request_id) <= 64:
        raise AppError("Noto'g'ri so'rov.")
    if kind == "stars" and type(stars) is int and stars in STARS_PACKS:
        price = stars * STARS_RATE
    elif kind == "premium":
        stars, price = 0, PREMIUM_PRICE
    else:
        raise AppError("Bunday paket yo'q.")
    await wallet.lock_user(db, user_id)
    existing = await db.one("SELECT * FROM orders WHERE user_id = :u AND request_id = :r", u=user_id, r=request_id)
    if existing:
        return existing
    order = await db.one(
        "INSERT INTO orders (user_id, kind, stars, target_username, price, request_id) "
        "VALUES (:u, :k, :s, :n, :p, :r) RETURNING *",
        u=user_id, k=kind, s=int(stars), n=username, p=price, r=request_id)
    await wallet.change_balance(db, user_id, -price, "order", f"order:{order['id']}", title(order))
    return order


async def set_status(db, order_id: int, status: str, admin_id: int) -> dict:
    order = await db.one("SELECT * FROM orders WHERE id = :i FOR UPDATE", i=order_id)
    if not order:
        raise AppError("Buyurtma topilmadi.", 404)
    if status not in TRANSITIONS.get(order["status"], set()):
        raise AppError("Buyurtma holatini bunday o'zgartirib bo'lmaydi.", 409)
    order = await db.one("UPDATE orders SET status = :s, admin_id = :a, updated_at = now() WHERE id = :i RETURNING *",
                         s=status, a=admin_id, i=order_id)
    if status == "cancelled":
        await wallet.change_balance(db, order["user_id"], order["price"], "refund", f"refund:{order_id}",
                                    f"Buyurtma #{order_id} bekor qilindi", admin_id)
    return order


async def mine(db, user_id: int) -> list[dict]:
    return await db.all("SELECT id, kind, stars, target_username, price, status, created_at FROM orders "
                        "WHERE user_id = :u ORDER BY id DESC LIMIT 30", u=user_id)
