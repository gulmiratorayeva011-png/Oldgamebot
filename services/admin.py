"""Admin rollari, ruxsatlar, statistika va jurnal."""
from datetime import timedelta

from services import wallet
from services.errors import AppError

PERMS = {
    "stats": "Statistika", "users": "Foydalanuvchilarni ko'rish", "balance": "Achko qo'shish/ayirish",
    "block": "Bloklash", "orders": "Buyurtmalar", "broadcast": "Xabar yuborish", "promo": "Promokodlar",
    "channels": "Kanallar", "games": "O'yin sozlamalari", "logs": "Admin jurnali",
    "topup": "Achko to'lovlari", "support": "Support javoblari",
}
ROLES = {
    "moderator": ["stats", "users", "block", "promo", "channels"],
    "operator": ["stats", "users", "orders", "topup", "support"],
    "support": ["users", "support"],
}


async def identity(db, settings, user_id: int) -> dict | None:
    if user_id == settings.super_admin_id:
        return {"id": user_id, "role": "super", "perms": list(PERMS), "super": True}
    row = await db.one("SELECT role, perms FROM admins WHERE user_id = :u", u=user_id)
    if not row:
        return None
    return {"id": user_id, "role": row["role"], "perms": [p for p in row["perms"].split(",") if p], "super": False}


async def log_action(db, admin_id: int, action: str, details: str = "") -> None:
    await db.all("INSERT INTO admin_logs (admin_id, action, details) VALUES (:a, :x, :d)",
                 a=admin_id, x=action, d=details[:500])


async def save_admin(db, settings, actor: int, user_id: int, role: str, perms: list | None) -> None:
    if role not in ROLES:
        raise AppError("Rol noto'g'ri.")
    if user_id == settings.super_admin_id or user_id <= 0:
        raise AppError("Bu ID'ni o'zgartirib bo'lmaydi.")
    chosen = ROLES[role] if perms is None else [p for p in perms if p in PERMS]
    await db.all(
        "INSERT INTO admins (user_id, role, perms, added_by) VALUES (:u, :r, :p, :a) "
        "ON CONFLICT (user_id) DO UPDATE SET role = EXCLUDED.role, perms = EXCLUDED.perms",
        u=user_id, r=role, p=",".join(chosen), a=actor)
    await log_action(db, actor, "admin_save", f"{user_id} {role} {','.join(chosen)}")


async def adjust_balance(db, actor: int, user_id: int, amount: int, note: str, request_id: str) -> int:
    if amount == 0 or abs(amount) > 1_000_000_000:
        raise AppError("Miqdor noto'g'ri.")
    if not 8 <= len(request_id) <= 64:
        raise AppError("Noto'g'ri so'rov.")
    key = f"admin:{actor}:{request_id}"
    done = await db.one("SELECT id FROM transactions WHERE idem_key = :k", k=key)
    balance = await wallet.change_balance(db, user_id, amount, "admin", key, note or "Admin", actor)
    if not done:
        await log_action(db, actor, "balance", f"{user_id} {amount:+d} {note}")
    return balance


async def search_users(db, query: str) -> list[dict]:
    query = query.strip().lstrip("@")
    columns = "id, username, first_name, balance, is_blocked, created_at"
    if query.isdigit() and len(query) < 19:
        return await db.all(f"SELECT {columns} FROM users WHERE id = :i", i=int(query))
    if query:
        return await db.all(f"SELECT {columns} FROM users WHERE lower(username) = :n LIMIT 30", n=query.lower())
    return await db.all(f"SELECT {columns} FROM users ORDER BY created_at DESC LIMIT 30")


async def dashboard(db, settings) -> dict:
    today = settings.today()
    since = today - timedelta(days=13)
    totals = await db.one(
        "SELECT (SELECT COUNT(*) FROM users) AS users, "
        "(SELECT COUNT(*) FROM users WHERE created_day = :d) AS today_users, "
        "(SELECT CAST(COALESCE(SUM(balance), 0) AS BIGINT) FROM users) AS points, "
        "(SELECT COUNT(*) FROM scores) AS plays, "
        "(SELECT COUNT(*) FROM orders) AS orders, "
        "(SELECT COUNT(*) FROM orders WHERE status = 'pending') AS pending, "
        "(SELECT COUNT(*) FROM referrals WHERE rewarded) AS referrals, "
        "(SELECT COUNT(*) FROM topups WHERE status = 'review') AS topups, "
        "(SELECT CAST(COALESCE(SUM(price), 0) AS BIGINT) FROM topups WHERE status = 'approved') AS income", d=today)
    games = await db.all(
        "SELECT g.title AS label, COUNT(s.id) AS value, CAST(COALESCE(SUM(s.reward), 0) AS BIGINT) AS rewards "
        "FROM games g LEFT JOIN scores s ON s.game = g.slug GROUP BY g.slug ORDER BY g.position")
    users = await db.all("SELECT created_day AS day, COUNT(*) AS value FROM users WHERE created_day >= :s "
                         "GROUP BY created_day", s=since)
    plays = await db.all("SELECT day, COUNT(*) AS value FROM scores WHERE day >= :s GROUP BY day", s=since)

    def series(rows):
        found = {r["day"]: r["value"] for r in rows}
        days = [since + timedelta(days=i) for i in range(14)]
        return [{"label": d.strftime("%d.%m"), "value": found.get(d, 0)} for d in days]

    return {"totals": totals, "games": games, "users": series(users), "plays": series(plays)}
