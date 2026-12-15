"""API va biznes mantiq sinovlari (haqiqiy PostgreSQL). Ishga tushirish: python -m tests.test_backend"""
import asyncio
import json
import subprocess
import threading
from datetime import timedelta

from backend import api
from backend.jsonutil import dumps
from services import backup, broadcast
from services.security import RateLimiter
from tests import fakes

database = fakes.fresh_database("gamebot_test")
telegram = fakes.FakeTelegram()
ctx = api.Context(database, fakes.settings(), telegram, RateLimiter(100000, 60))
PASSED = []


async def call(uid, method, path, body=None, query=None, status=200, auth=None):
    headers = {"authorization": "tma " + (auth if auth is not None else fakes.init_data(uid))}
    code, result = await api.dispatch(ctx, method, path, headers, body, query)
    assert code == status, f"{method} {path}: {code} != {status}: {result}"
    return json.loads(dumps(result))


async def sql(query, **params):
    async with database.tx() as db:
        return await db.all(query, **params)


async def balance(uid):
    return (await sql("SELECT balance FROM users WHERE id = :i", i=uid))[0]["balance"]


def ok(name):
    PASSED.append(name)
    print("OK", name)


def in_threads(n, factory):
    """Parallel so'rovlar: har biri alohida oqim va alohida baza ulanishida."""
    results = []
    threads = [threading.Thread(target=lambda i=i: results.append(asyncio.run(factory(i)))) for i in range(n)]
    for t in threads:
        t.start()
    for t in threads:
        t.join()
    return results


async def raw(uid, method, path, body=None):
    return (await api.dispatch(ctx, method, path, {"authorization": "tma " + fakes.init_data(uid)}, body, {}))[0]


async def play_through_api(uid, slug, seed_override=1):
    start = await call(uid, "POST", f"/api/games/{slug}/start", {})
    await sql("UPDATE game_sessions SET seed = :s WHERE id = :i", s=seed_override, i=start["session"])
    run = json.loads(subprocess.check_output(["node", "tests/bots.js", slug, str(seed_override), "20000"]))
    # Seans uzoq vaqt oldin boshlangandek (aks holda vaqt tekshiruvi rad etadi).
    await sql("UPDATE game_sessions SET started_at = :t WHERE id = :i",
              t=ctx.settings.now() - timedelta(hours=1), i=start["session"])
    return start["session"], run


async def main():
    await call(1, "GET", "/api/me", auth="", status=401)
    await call(1, "GET", "/api/me", auth=fakes.init_data(1, token="999:WRONG"), status=401)
    await call(1, "GET", "/api/me", auth=fakes.init_data(1, age=90000), status=401)
    await call(1, "GET", "/api/me", auth=fakes.init_data(1).replace("Ali", "Vali"), status=401)
    me = await call(1, "GET", "/api/me")
    assert me["user"]["balance"] == 0 and me["referral_link"].endswith("ref_1")
    ok("initData tekshiruvi (bo'sh, soxta, eskirgan, o'zgartirilgan rad etildi)")

    for slug in ("tetris", "flappy", "snake", "2048", "pong", "breakout", "memory"):
        sid, run = await play_through_api(1, slug)
        before = await balance(1)
        result = await call(1, "POST", f"/api/sessions/{sid}/finish",
                            {"ticks": run["ticks"], "inputs": run["inputs"], "score": 10**9})
        game = (await sql("SELECT * FROM games WHERE slug = :s", s=slug))[0]
        expected = min(run["score"] // game["unit_size"] * game["unit_reward"], game["daily_limit"])
        assert result["score"] == run["score"] and result["reward"] == expected, (slug, result, run["score"])
        assert await balance(1) == before + expected
        await call(1, "POST", f"/api/sessions/{sid}/finish", {"ticks": run["ticks"], "inputs": run["inputs"]}, status=409)
    ok("7 ta o'yin: server natijani qayta hisobladi, mukofot bir marta berildi")

    sid, run = await play_through_api(1, "flappy")
    result = await call(1, "POST", f"/api/sessions/{sid}/finish", {"ticks": run["ticks"], "inputs": run["inputs"]})
    assert run["score"] > 0
    history = await call(1, "GET", "/api/games/flappy/history")
    assert history[0]["score"] == run["score"]
    ok(f"Flappy: {run['score']} to'siq, har biriga 2 achko; tarix saqlandi")

    start = await call(2, "POST", "/api/games/snake/start", {})
    await call(2, "POST", f"/api/sessions/{start['session']}/finish", {"ticks": 100000, "inputs": []}, status=400)
    await call(3, "POST", f"/api/sessions/{start['session']}/finish", {"ticks": 1, "inputs": []}, status=404)
    await call(2, "POST", "/api/games/snake/start", {})
    await call(2, "POST", f"/api/sessions/{start['session']}/finish", {"ticks": 1, "inputs": []}, status=409)
    ok("vaqtdan tez, begona va eskirgan seanslar rad etildi")

    await sql("UPDATE games SET daily_limit = 3 WHERE slug = 'flappy'")
    await sql("DELETE FROM scores WHERE game = 'flappy'")
    for expected in (3, 0):
        sid, run = await play_through_api(4, "flappy")
        result = await call(4, "POST", f"/api/sessions/{sid}/finish", {"ticks": run["ticks"], "inputs": run["inputs"]})
        assert result["reward"] == expected, result
    ok("kunlik limit ishlaydi")

    sid, run = await play_through_api(5, "flappy")
    codes = in_threads(6, lambda i: raw(5, "POST", f"/api/sessions/{sid}/finish",
                                        {"ticks": run["ticks"], "inputs": run["inputs"]}))
    assert sorted(codes) == [200, 409, 409, 409, 409, 409], codes
    assert await balance(5) == 3
    ok("6 ta parallel yakunlash: faqat bittasi mukofot oldi")

    # ---- admin va achko ----
    await call(1, "GET", "/api/admin/me", status=403)
    await call(fakes.SUPER, "GET", "/api/admin/me")
    body = {"amount": 5_000_000, "note": "test", "request_id": "request-0001"}
    for _ in range(2):
        assert (await call(fakes.SUPER, "POST", "/api/admin/users/2/balance", body))["balance"] == 5_000_000
    await call(fakes.SUPER, "POST", "/api/admin/users/2/balance",
               {"amount": -6_000_000, "request_id": "request-0002"}, status=400)
    assert await balance(2) == 5_000_000
    ok("admin achko qo'shishi takrorlanmaydi, balans manfiy bo'lmaydi")

    order = {"kind": "premium", "username": "@some_user", "request_id": "order-req-1"}
    first = await call(2, "POST", "/api/orders", order)
    second = await call(2, "POST", "/api/orders", order)
    assert first["id"] == second["id"] and await balance(2) == 3_500_000
    await call(2, "POST", "/api/orders", {"kind": "stars", "stars": 51, "username": "abcd", "request_id": "order-req-2"},
               status=400)
    await call(2, "POST", "/api/orders", {"kind": "premium", "username": "a'; DROP TABLE users;--",
                                          "request_id": "order-req-3"}, status=400)
    codes = in_threads(8, lambda i: raw(2, "POST", "/api/orders",
                                        {"kind": "stars", "stars": 300, "username": "abcd", "request_id": f"parallel-{i}"}))
    assert codes.count(200) == 2 and await balance(2) == 500_000, (codes, await balance(2))
    ok("buyurtma: takrorsiz, 8 ta parallel so'rovda ortiqcha sarflanmadi")

    path = f"/api/admin/orders/{first['id']}"
    await call(fakes.SUPER, "POST", path, {"status": "processing"})
    await call(fakes.SUPER, "POST", path, {"status": "cancelled"})
    await call(fakes.SUPER, "POST", path, {"status": "cancelled"}, status=409)
    await call(fakes.SUPER, "POST", path, {"status": "done"}, status=409)
    assert await balance(2) == 2_000_000
    await asyncio.sleep(0.05)
    assert any(chat == 2 and "qaytarildi" in text for chat, text in telegram.sent)
    await call(fakes.SUPER, "GET", "/api/admin/orders", query={"status": "pending"})
    ok("buyurtma holatlari, bekor qilishda bir marta qaytarish, foydalanuvchiga xabar")

    # ---- rollar ----
    await call(fakes.SUPER, "POST", "/api/admin/admins", {"user_id": 3, "role": "support"})
    await call(3, "GET", "/api/admin/users", query={"q": "2"})
    await call(3, "GET", "/api/admin/dashboard", status=403)
    await call(3, "POST", "/api/admin/users/2/balance", body, status=403)
    await call(3, "POST", "/api/admin/admins", {"user_id": 4, "role": "operator"}, status=403)
    await call(fakes.SUPER, "POST", "/api/admin/admins", {"user_id": 3, "role": "support", "perms": ["stats"]})
    await call(3, "GET", "/api/admin/dashboard")
    await call(3, "GET", "/api/admin/users", status=403)
    await call(fakes.SUPER, "DELETE", "/api/admin/admins/3")
    await call(3, "GET", "/api/admin/me", status=403)
    ok("rollar va alohida ruxsatlar; adminlarni faqat Super Admin boshqaradi")

    await call(fakes.SUPER, "POST", "/api/admin/users/4/block", {"blocked": True})
    await call(4, "GET", "/api/me", status=403)
    await call(fakes.SUPER, "POST", "/api/admin/users/4/block", {"blocked": False})
    await call(4, "GET", "/api/me")
    ok("bloklash va ochish")

    # ---- majburiy obuna va referal ----
    await call(fakes.SUPER, "POST", "/api/admin/channels", {"chat_id": "@mychannel", "title": "Kanal"})
    from services import users
    async with database.tx() as db:
        await users.upsert(db, ctx.settings, {"id": 50, "first_name": "Do'st"}, referrer=1)
        await users.upsert(db, ctx.settings, {"id": 50, "first_name": "Do'st"}, referrer=2)
        await users.upsert(db, ctx.settings, {"id": 51, "first_name": "O'zi"}, referrer=51)
    before = await balance(1)
    assert (await call(50, "GET", "/api/me"))["channels"]
    await call(50, "POST", "/api/games/snake/start", {}, status=403)
    await call(50, "POST", "/api/promo", {"code": "X"}, status=403)
    assert await balance(1) == before
    telegram.subscribed |= {("@mychannel", u) for u in (50, 51, 1, 6, 7, 8)}
    await call(50, "GET", "/api/me")
    await call(50, "GET", "/api/me")
    assert await balance(1) == before + 100
    assert len(await sql("SELECT * FROM referrals")) == 1
    await call(50, "POST", "/api/games/snake/start", {})
    top = await call(1, "GET", "/api/top")
    assert top["referrals"][0]["id"] == 1 and top["balance"][0]["id"] == 2
    ok("majburiy obuna bloklaydi; referal 1 marta 100 achko; o'zini taklif qilib bo'lmaydi; reyting")

    # ---- promokod ----
    await call(fakes.SUPER, "POST", "/api/admin/settings", {"referral_reward": 100, "announce_chat": "@mychannel"})
    created = await call(fakes.SUPER, "POST", "/api/admin/promos",
                         {"code": "yangi2027", "reward": 500, "max_uses": 2, "announce": True,
                          "expires_at": "2099-01-01T00:00:00.000Z"})
    assert created["announced"] and "YANGI2027" in telegram.sent[-1][1]
    await call(6, "POST", "/api/promo", {"code": "yangi2027"})
    await call(6, "POST", "/api/promo", {"code": "YANGI2027"}, status=400)
    codes = in_threads(2, lambda i: raw(7 + i, "POST", "/api/promo", {"code": "YANGI2027"}))
    assert sorted(codes) == [200, 400], codes
    await call(fakes.SUPER, "POST", f"/api/admin/promos/{created['id']}",
               {"code": "YANGI2027", "reward": 500, "max_uses": 9, "expires_at": "2020-01-01T00:00:00Z"})
    await call(1, "POST", "/api/promo", {"code": "YANGI2027"}, status=400)
    listing = await call(fakes.SUPER, "GET", "/api/admin/promos")
    assert listing[0]["used"] == 2 and listing[0]["given"] == 1000
    await call(fakes.SUPER, "DELETE", f"/api/admin/promos/{created['id']}")
    assert await call(fakes.SUPER, "GET", "/api/admin/promos") == []
    ok("promokod: yaratish, e'lon, limit, muddat, tahrirlash, o'chirish, statistika")

    # ---- qolgan admin bo'limlari ----
    games = await call(fakes.SUPER, "GET", "/api/admin/games")
    assert len(games["games"]) == 16
    await call(fakes.SUPER, "POST", "/api/admin/games/flappy",
               {"unit_size": 1, "unit_reward": 2, "daily_limit": 500, "enabled": False})
    await call(1, "POST", "/api/games/flappy/start", {}, status=404)
    stats = await call(fakes.SUPER, "GET", "/api/admin/dashboard")
    assert stats["totals"]["users"] >= 8 and len(stats["users"]) == 14 and len(stats["games"]) == 16
    for path in ("channels", "logs", "users", "users/2", "broadcasts", "admins", "promos"):
        await call(fakes.SUPER, "GET", f"/api/admin/{path}")
    await call(1, "GET", "/api/shop")
    await call(1, "GET", "/api/history")
    await call(1, "GET", "/api/games")
    ok("o'yin sozlamalari, dashboard, barcha ro'yxatlar")

    async with database.tx() as db:
        item = await broadcast.create(db, fakes.SUPER, {"body": "Salom <b>", "button_text": "Ochish",
                                                        "button_url": "https://t.me/x"})
    await broadcast.run(database, telegram, item["id"], delay=0)
    row = (await sql("SELECT * FROM broadcasts WHERE id = :i", i=item["id"]))[0]
    assert row["status"] == "done" and row["sent"] == row["total"] > 5
    ok(f"ommaviy xabar: {row['sent']}/{row['total']}")

    await call(fakes.SUPER, "POST", "/api/admin/backup", {})
    blob = telegram.files[-1][2]
    other = fakes.fresh_database("gamebot_restore")
    await backup.restore(other, blob)
    async with other.tx() as db:
        for table in backup.TABLES:
            count = await db.one(f"SELECT COUNT(*) AS c FROM {table}")
            source = await sql(f"SELECT COUNT(*) AS c FROM {table}")
            assert abs(count["c"] - source[0]["c"]) <= (table == "admin_logs"), table
    ok("backup olindi va bo'sh bazaga tiklandi")

    mismatch = await sql(
        "SELECT u.id FROM users u LEFT JOIN transactions t ON t.user_id = u.id GROUP BY u.id "
        "HAVING u.balance <> COALESCE(SUM(t.amount), 0)")
    assert not mismatch, mismatch
    ok("barcha balanslar tranzaksiyalar yig'indisiga teng")

    # ---- yangi o'yinlar, kunlik bonus, ketma-ket kunlar, vazifalar, daraja ----
    await sql("DELETE FROM channels")
    uid = 500
    await call(uid, "GET", "/api/me")
    data = await call(uid, "GET", "/api/rewards")
    assert data["bonus"] == {"amounts": [20, 30, 40, 50, 60, 70, 100], "streak": 0, "day": 0, "claimed": False, "amount": 20}
    codes = []

    async def press(_):
        codes.append(await raw(uid, "POST", "/api/rewards/bonus", {}))
    in_threads(8, press)
    assert codes.count(200) == 1 and await balance(uid) == 20, codes
    today = ctx.settings.today()
    await sql("UPDATE users SET bonus_day = :d WHERE id = :i", d=today - timedelta(days=1), i=uid)
    await sql("UPDATE transactions SET idem_key = 'kecha' WHERE idem_key = :k", k=f"bonus:{uid}:{today}")
    assert (await call(uid, "POST", "/api/rewards/bonus", {}))["reward"] == 30
    await sql("UPDATE users SET bonus_day = :d WHERE id = :i", d=today - timedelta(days=3), i=uid)
    after = (await call(uid, "GET", "/api/rewards"))["bonus"]
    assert (after["streak"], after["day"], after["amount"]) == (0, 0, 20)
    ok("kunlik bonus: parallel 8 bosishdan 1 tasi o'tdi, ketma-ket kunlar va uzilish")

    await call(uid, "POST", "/api/rewards/tasks/play", {}, status=400)
    await call(uid, "POST", "/api/rewards/tasks/yoq", {}, status=400)
    for slug in ("ninja", "knife", "mole"):
        sid, run = await play_through_api(uid, slug)
        result = await call(uid, "POST", f"/api/sessions/{sid}/finish",
                            {"ticks": run["ticks"], "inputs": run["inputs"], "score": 10**9})
        assert result["score"] == run["score"] and result["reward"] > 0, (slug, result, run["score"])
    data = await call(uid, "GET", "/api/rewards")
    ready = [t for t in data["tasks"] if t["ready"]]
    assert [t["key"] for t in ready][:2] == ["play", "variety"], data["tasks"]
    before = await balance(uid)
    for task in ready:
        await call(uid, "POST", f"/api/rewards/tasks/{task['key']}", {})
        await call(uid, "POST", f"/api/rewards/tasks/{task['key']}", {}, status=400)
    assert await balance(uid) - before == sum(t["reward"] for t in ready)
    me = await call(uid, "GET", "/api/me")
    assert me["level"]["name"] == "Bronza" and me["level"]["next"] == 5000
    await call(fakes.SUPER, "POST", "/api/admin/settings", {"referral_reward": 100, "daily_bonus": "1,2,x"}, status=400)
    await call(fakes.SUPER, "POST", "/api/admin/settings", {"referral_reward": 100, "task_rewards": "1,2"}, status=400)
    await call(fakes.SUPER, "POST", "/api/admin/settings", {"referral_reward": 100, "daily_bonus": "5, 10"})
    assert (await call(uid, "GET", "/api/rewards"))["bonus"]["amounts"] == [5, 10]
    ok(f"3 ta yangi o'yin, vazifalar ({len(ready)} tasi bajarildi, har biri bir marta), admin sozlamalari")

    limiter = RateLimiter(3, 60)
    for _ in range(3):
        limiter.check("a")
    try:
        limiter.check("a")
        raise AssertionError("limit")
    except Exception as exc:
        assert getattr(exc, "status", 0) == 429
    ok("rate limit")
    print(f"\n{len(PASSED)} ta guruh muvaffaqiyatli.")


asyncio.run(main())
