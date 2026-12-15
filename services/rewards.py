"""Kunlik bonus (ketma-ket kunlar), kunlik vazifalar va darajalar."""
from datetime import timedelta

from services import wallet
from services.errors import AppError

LEVELS = ((0, "🥉", "Bronza"), (5000, "🥈", "Kumush"), (25000, "🥇", "Oltin"), (100000, "💠", "Platina"),
          (500000, "💎", "Olmos"))
TASKS = (  # kalit, nom, maqsad
    ("play", "3 marta o'ynang", 3),
    ("variety", "3 xil o'yin o'ynang", 3),
    ("earn", "O'yinlardan 100 achko yig'ing", 100),
)


def parse_amounts(value: str, count: int | None = None) -> list[int]:
    try:
        amounts = [int(x) for x in value.split(",")]
    except ValueError as exc:
        raise AppError("Sonlarni vergul bilan yozing, masalan 20,30,40.") from exc
    if not 1 <= len(amounts) <= 14 or (count and len(amounts) != count) or any(not 0 <= a <= 100000 for a in amounts):
        raise AppError("Qiymatlar soni yoki miqdori noto'g'ri.")
    return amounts


async def _amounts(db, key: str) -> list[int]:
    row = await db.one("SELECT value FROM settings WHERE key = :k", k=key)
    return parse_amounts(row["value"])


async def level(db, user_id: int) -> dict:
    total = (await db.one(
        "SELECT CAST(COALESCE(SUM(amount), 0) AS BIGINT) AS s FROM transactions "
        "WHERE user_id = :u AND amount > 0 AND kind <> 'refund'", u=user_id))["s"]
    index = max(i for i, item in enumerate(LEVELS) if total >= item[0])
    start, icon, name = LEVELS[index]
    goal = LEVELS[index + 1][0] if index + 1 < len(LEVELS) else None
    percent = 100 if goal is None else int((total - start) * 100 / (goal - start))
    return {"icon": icon, "name": name, "total": total, "next": goal, "percent": percent}


async def status(db, settings, user_id: int) -> dict:
    today = settings.today()
    user = await db.one("SELECT streak, bonus_day FROM users WHERE id = :i", i=user_id)
    amounts = await _amounts(db, "daily_bonus")
    claimed = user["bonus_day"] == today
    alive = claimed or user["bonus_day"] == today - timedelta(days=1)
    streak = user["streak"] if alive else 0
    day = (streak - 1 if claimed else streak) % len(amounts)      # bugungi katak

    stats = await db.one(
        "SELECT COUNT(*) AS play, COUNT(DISTINCT game) AS variety, CAST(COALESCE(SUM(reward), 0) AS BIGINT) AS earn "
        "FROM scores WHERE user_id = :u AND day = :d", u=user_id, d=today)
    done = {r["idem_key"] for r in await db.all(
        "SELECT idem_key FROM transactions WHERE user_id = :u AND kind = 'task' AND idem_key LIKE :p",
        u=user_id, p=f"task:{user_id}:{today}:%")}
    rewards = await _amounts(db, "task_rewards")
    tasks = [{"key": key, "title": title, "target": target, "progress": min(stats[key], target),
              "reward": rewards[i] if i < len(rewards) else 0, "ready": stats[key] >= target,
              "claimed": f"task:{user_id}:{today}:{key}" in done}
             for i, (key, title, target) in enumerate(TASKS)]
    return {"bonus": {"amounts": amounts, "streak": streak, "day": day, "claimed": claimed, "amount": amounts[day]},
            "tasks": tasks, "level": await level(db, user_id)}


async def claim_bonus(db, settings, user_id: int) -> dict:
    await wallet.lock_user(db, user_id)          # parallel bosishlar navbatga turadi
    bonus = (await status(db, settings, user_id))["bonus"]
    if bonus["claimed"]:
        raise AppError("Bugungi bonus olingan. Ertaga qayting.")
    today = settings.today()
    balance = await wallet.change_balance(db, user_id, bonus["amount"], "bonus", f"bonus:{user_id}:{today}",
                                          "Kunlik bonus")
    await db.all("UPDATE users SET streak = :s, bonus_day = :d WHERE id = :i",
                 s=bonus["streak"] + 1, d=today, i=user_id)
    return {"reward": bonus["amount"], "balance": balance, "streak": bonus["streak"] + 1}


async def claim_task(db, settings, user_id: int, key: str) -> dict:
    await wallet.lock_user(db, user_id)
    task = next((t for t in (await status(db, settings, user_id))["tasks"] if t["key"] == key), None)
    if not task:
        raise AppError("Noto'g'ri so'rov.")
    if task["claimed"]:
        raise AppError("Bu mukofot olingan.")
    if not task["ready"]:
        raise AppError("Vazifa hali bajarilmagan.")
    balance = await wallet.change_balance(db, user_id, task["reward"], "task",
                                          f"task:{user_id}:{settings.today()}:{key}", "Vazifa mukofoti")
    return {"reward": task["reward"], "balance": balance}
