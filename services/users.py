"""Foydalanuvchi, referal, majburiy obuna va reyting."""
from services import wallet
from services.errors import AppError


async def upsert(db, settings, tg: dict, referrer: int | None = None) -> tuple[dict, bool]:
    uid = int(tg["id"])
    values = dict(username=(tg.get("username") or None), name=(tg.get("first_name") or "")[:128],
                  photo=tg.get("photo_url") or None)
    created = await db.one(
        "INSERT INTO users (id, username, first_name, photo_url, created_day) "
        "VALUES (:id, :username, :name, :photo, :day) ON CONFLICT (id) DO NOTHING RETURNING id",
        id=uid, day=settings.today(), **values)
    if created:
        # Faqat yangi foydalanuvchi referal bo'la oladi; o'zini o'zi taklif qilib bo'lmaydi.
        if referrer and referrer != uid and await db.one("SELECT id FROM users WHERE id = :id", id=referrer):
            await db.all("INSERT INTO referrals (invited_id, inviter_id) VALUES (:a, :b) "
                         "ON CONFLICT (invited_id) DO NOTHING", a=uid, b=referrer)
    else:
        await db.all("UPDATE users SET username = :username, first_name = :name, "
                     "photo_url = COALESCE(:photo, photo_url) WHERE id = :id", id=uid, **values)
    return await db.one("SELECT * FROM users WHERE id = :id", id=uid), bool(created)


async def missing_channels(db, telegram, user_id: int) -> list[dict]:
    rows = await db.all("SELECT chat_id, title, url FROM channels ORDER BY id")
    return [r for r in rows if not await telegram.is_member(r["chat_id"], user_id)]


async def require_subscription(database, telegram, user_id: int) -> None:
    async with database.tx() as db:
        channels = await db.all("SELECT chat_id, title, url FROM channels ORDER BY id")
    missing = [c for c in channels if not await telegram.is_member(c["chat_id"], user_id)]
    if missing:
        raise AppError("Avval kanallarga obuna bo'ling.", 403, {"channels": missing})


async def confirm_referral(db, invited_id: int) -> int | None:
    """Obuna tasdiqlangach taklif qiluvchiga bir marta mukofot beradi."""
    row = await db.one("UPDATE referrals SET rewarded = TRUE WHERE invited_id = :id AND rewarded = FALSE "
                       "RETURNING inviter_id", id=invited_id)
    if not row:
        return None
    setting = await db.one("SELECT value FROM settings WHERE key = 'referral_reward'")
    reward = int(setting["value"]) if setting else 100
    await wallet.change_balance(db, row["inviter_id"], reward, "referral", f"referral:{invited_id}", "Referal bonusi")
    return row["inviter_id"]


async def referral_stats(db, user_id: int) -> dict:
    row = await db.one(
        "SELECT COUNT(*) AS total, COUNT(*) FILTER (WHERE rewarded) AS active "
        "FROM referrals WHERE inviter_id = :id", id=user_id)
    earned = await db.one(
        "SELECT CAST(COALESCE(SUM(amount), 0) AS BIGINT) AS s FROM transactions "
        "WHERE user_id = :id AND kind = 'referral'", id=user_id)
    return {"total": row["total"], "active": row["active"], "earned": earned["s"]}


async def top_balance(db, limit: int = 100) -> list[dict]:
    return await db.all(
        "SELECT id, first_name, photo_url, balance AS result FROM users "
        "WHERE is_blocked = FALSE ORDER BY balance DESC, id LIMIT :lim", lim=limit)


async def top_referrals(db, limit: int = 50) -> list[dict]:
    return await db.all(
        "SELECT u.id, u.first_name, u.photo_url, COUNT(*) AS result FROM referrals r "
        "JOIN users u ON u.id = r.inviter_id WHERE r.rewarded AND u.is_blocked = FALSE "
        "GROUP BY u.id ORDER BY result DESC, u.id LIMIT :lim", lim=limit)


async def rank(db, user_id: int) -> int:
    row = await db.one(
        "SELECT COUNT(*) + 1 AS r FROM users o, users me WHERE me.id = :id AND o.is_blocked = FALSE "
        "AND (o.balance > me.balance OR (o.balance = me.balance AND o.id < me.id))", id=user_id)
    return row["r"]
