"""Botning o'zi (tillar, menyu, to'lov, support, kanal, 2048). Ishga tushirish: python -m tests.test_flow"""
import asyncio

from backend import api
from bot import flow
from services.security import RateLimiter
from tests import fakes

database = fakes.fresh_database("gamebot_flow")
telegram = fakes.FakeTelegram()
ctx = api.Context(database, fakes.settings(), telegram, RateLimiter(100000, 60))
CHANNEL = "@buyurtmalar"


def tg(uid):
    return {"id": uid, "username": f"user{uid}", "first_name": f"U{uid}"}


async def call(uid, method, path, body=None, status=200, query=None):
    code, result = await api.dispatch(ctx, method, path, {"authorization": "tma " + fakes.init_data(uid)}, body, query)
    assert code == status, f"{method} {path}: {code} != {status}: {result}"
    return result


async def sql(query, **params):
    async with database.tx() as db:
        return await db.all(query, **params)


def texts(replies):
    return "\n".join(r.text for r in replies)


def data_buttons(replies):
    return [b[2] for r in replies for row in (r.buttons or []) for b in row if b[1] == "cb"]


def ok(name):
    print("OK", name)


async def main():
    boss, user, friend = fakes.SUPER, 10, 11

    # ---- til tanlash ----
    replies = await flow.start(ctx, tg(user))
    assert data_buttons(replies) == ["lang:uz", "lang:ru", "lang:en"]
    replies = await flow.callback(ctx, tg(user), "lang:ru")
    assert "Привет" in texts(replies) and replies[1].menu[0] == ["🎮 Игры", "👤 Профиль"]
    assert telegram.localized[-1] == (user, "ru")
    await flow.start(ctx, tg(friend), user)
    await flow.callback(ctx, tg(friend), "lang:en")
    assert any(chat == user and "реферала" in text for chat, text, _ in telegram.messages)
    for label, marker in (("👤 Profile", "🆔"), ("🎮 Games", "2048"), ("🛍 Shop", "1 Stars = 5000"),
                          ("💳 Buy points", "Buy points"), ("🏆 Leaderboard", "TOP 10"), ("👥 Referrals", "ref_11"),
                          ("📖 Guide", "Guide"), ("⚙️ Language & colour", "Choose a language")):
        replies = await flow.text(ctx, tg(friend), label)
        assert marker in texts(replies), (label, texts(replies))
    for name in flow.COMMANDS:
        assert await flow.command(ctx, tg(friend), name), name
    assert "баланс" in texts(await flow.command(ctx, tg(user), "balance"))
    for data in ("history", "orders", "top", "topref"):
        assert texts(await flow.callback(ctx, tg(friend), data))
    ok("uz/ru/en: tanlash, menyu, buyruqlar, referal xabari tanlangan tilda")

    # ---- mavzu ----
    await flow.callback(ctx, tg(friend), "theme:violet")
    me = await call(friend, "GET", "/api/me")
    assert me["user"]["theme"] == "violet" and me["user"]["lang"] == "en"
    await call(friend, "POST", "/api/prefs", {"theme": "gold", "lang": "uz"})
    me = await call(friend, "GET", "/api/me")
    assert me["user"]["theme"] == "gold" and me["user"]["lang"] == "uz"
    await call(friend, "POST", "/api/prefs", {"theme": "x'"}, status=400)
    error = await call(user, "POST", "/api/promo", {"code": "YOQ"}, status=400)
    assert error["error"] == "Промокод не найден.", error
    ok("rang va til saqlanadi, API xatolari tanlangan tilda")

    # ---- achko sotib olish ----
    assert "не настроена" in texts(await flow.callback(ctx, tg(user), "tb:25000"))
    settings = {"card_number": "8600 1234 5678 9012", "card_holder": "Ali V", "order_chat": CHANNEL,
                "topup_packs": (await call(boss, "GET", "/api/admin/payment"))["topup_packs"]}
    await call(boss, "POST", "/api/admin/payment", settings)
    await call(user, "POST", "/api/admin/payment", settings, status=403)
    await call(boss, "POST", "/api/admin/payment", {**settings, "card_number": "12"}, status=400)
    await call(boss, "POST", "/api/admin/payment", {**settings, "topup_packs": "salom"}, status=400)
    info = await call(user, "GET", "/api/topups")
    assert [(p["amount"], p["price"]) for p in info["packs"]] == [
        (25000, 1000), (50000, 2000), (100000, 4000), (125000, 5000), (250000, 10000), (500000, 20000), (1000000, 40000)]
    assert len(data_buttons(await flow.command(ctx, tg(user), "buy"))) == 7
    assert "Нет ожидающего" in texts(await flow.photo(ctx, tg(user), "f0", "u0"))
    assert "Такого пакета нет" in texts(await flow.callback(ctx, tg(user), "tb:26000"))
    replies = await flow.callback(ctx, tg(user), "tb:25000")
    assert "8600123456789012" in texts(replies) and "1000 сум" in texts(replies)
    assert "Чек получен" in texts(await flow.photo(ctx, tg(user), "file1", "uniq1"))
    notice = [m for m in telegram.messages if m[0] == boss and m[2].get("photo") == "file1"]
    assert notice and notice[-1][2]["buttons"]
    before = (await sql("SELECT balance FROM users WHERE id = :i", i=user))[0]["balance"]
    topup = (await call(boss, "GET", "/api/admin/topups"))[0]
    assert "Ruxsat yo'q." not in texts(await flow.callback(ctx, tg(boss), f"tp:ok:{topup['id']}"))
    assert (await sql("SELECT balance FROM users WHERE id = :i", i=user))[0]["balance"] == before + 25000
    await call(boss, "POST", f"/api/admin/topups/{topup['id']}", {"approve": True}, status=409)
    await call(user, "POST", f"/api/admin/topups/{topup['id']}", {"approve": True}, status=403)
    assert (await flow.callback(ctx, tg(friend), f"tp:ok:{topup['id']}"))
    # bir chek ikki marta ishlamaydi
    await flow.callback(ctx, tg(friend), "tb:50000")
    assert "avval yuborilgan" in texts(await flow.photo(ctx, tg(friend), "file1", "uniq1"))
    await flow.photo(ctx, tg(friend), "file2", "uniq2")
    second = (await call(boss, "GET", "/api/admin/topups"))[0]
    await call(boss, "POST", f"/api/admin/topups/{second['id']}/receipt", {})
    before = (await sql("SELECT balance FROM users WHERE id = :i", i=friend))[0]["balance"]
    await call(boss, "POST", f"/api/admin/topups/{second['id']}", {"approve": False})
    assert (await sql("SELECT balance FROM users WHERE id = :i", i=friend))[0]["balance"] == before
    ok("achko xaridi: paketlar, chek, tasdiq/rad, bir marta qo'shish, takroriy chek rad")

    # ---- do'kon (chatda) va buyurtma kanali ----
    await sql("UPDATE users SET balance = balance + 2000000 WHERE id = :i", i=user)
    await flow.command(ctx, tg(user), "shop")
    await flow.callback(ctx, tg(user), "buy:stars:50")
    assert "Неверный username" in texts(await flow.text(ctx, tg(user), "??"))
    assert "принят" in texts(await flow.text(ctx, tg(user), "@dostim"))
    order = (await call(boss, "GET", "/api/admin/orders", query={"status": "pending"}))[0]
    assert order["target_username"] == "dostim" and order["price"] == 250000
    assert not any(chat == CHANNEL for chat, _, _ in telegram.messages)
    result = await call(boss, "POST", f"/api/admin/orders/{order['id']}", {"status": "done"})
    posts = [text for chat, text, _ in telegram.messages if chat == CHANNEL]
    assert result["channel"] is True and len(posts) == 1 and "dos***" in posts[0] and "dostim" not in posts[0]
    assert telegram.messages[-2][0] == user and "Выполнен" in telegram.messages[-2][1]
    ok("chatda Stars buyurtmasi, bajarilganda kanalga e'lon (username yashirilgan)")

    # ---- support ----
    await flow.command(ctx, tg(user), "support")
    assert "отправлено" in texts(await flow.text(ctx, tg(user), "Salom, yordam <b>"))
    assert telegram.messages[-1][0] == boss and telegram.messages[-1][2]["buttons"][0][0][2] == f"sup:{user}"
    await flow.callback(ctx, tg(boss), f"sup:{user}")
    assert "yuborildi" in texts(await flow.text(ctx, tg(boss), "Javob shu"))
    assert telegram.messages[-1][0] == user and "Ответ поддержки" in telegram.messages[-1][1]
    thread = await call(user, "GET", "/api/support")
    assert [m["from_admin"] for m in thread] == [False, True]
    for i in range(5):
        await call(user, "POST", "/api/support", {"body": f"xabar {i}"})
    await call(user, "POST", "/api/support", {"body": "yana"}, status=429)
    await call(user, "POST", "/api/support", {"body": "  "}, status=400)
    assert (await call(boss, "GET", "/api/admin/support"))[0]["user_id"] == user
    await call(boss, "POST", f"/api/admin/support/{user}", {"body": "ok"})
    await call(boss, "GET", f"/api/admin/support/{user}")
    await call(friend, "GET", "/api/admin/support", status=403)
    await sql("UPDATE users SET state = :s WHERE id = :i", s=f"reply:{user}", i=friend)
    assert "Ruxsat" in texts(await flow.text(ctx, tg(friend), "soxta javob"))
    ok("support: yozish, admin javobi, spam cheklovi, ruxsatlar")

    # ---- promo ----
    await call(boss, "POST", "/api/admin/promos", {"code": "BOTKOD", "reward": 70, "max_uses": 5})
    await flow.command(ctx, tg(friend), "promo")
    assert "+70" in texts(await flow.text(ctx, tg(friend), "botkod"))
    ok("promokod botning o'zida")

    # ---- 2048 chatda ----
    replies = await flow.callback(ctx, tg(user), "g:new")
    moves = [d for d in data_buttons(replies) if d.startswith("g:m:")]
    assert len(moves) == 4 and len(replies[0].buttons[:4]) == 4
    sid = moves[0].split(":")[2]
    for i in range(12):
        replies = await flow.callback(ctx, tg(user), f"g:m:{sid}:{[1, 4, 2, 3][i % 4]}")
    assert "2048" in texts(replies)
    assert "Seans topilmadi" in texts(await flow.callback(ctx, tg(friend), f"g:end:{sid}"))
    # vaqt tekshiruvi: tezkor bosishlar ham qabul qilinadi (12 yurish)
    final = texts(await flow.callback(ctx, tg(user), f"g:end:{sid}"))
    assert "Игра окончена" in final, final
    assert "уже завершена" in texts(await flow.callback(ctx, tg(user), f"g:m:{sid}:1"))
    ok("2048 chat ichida: yurish, yakunlash, mukofot serverda, takrorlanmaydi")

    # ---- majburiy obuna ----
    await call(boss, "POST", "/api/admin/channels", {"chat_id": "@kanal1", "title": "Kanal"})
    for label in ("🛍 Магазин", "🎮 Игры", "💳 Купить очки", "🎁 Промокод"):
        assert "check_sub" in data_buttons(await flow.text(ctx, tg(user), label)), label
    assert "Инструкция" in texts(await flow.text(ctx, tg(user), "📖 Инструкция"))
    assert "Подпишитесь" in texts(await flow.callback(ctx, tg(user), "g:new")).replace("Сначала подпишитесь", "Подпишитесь")
    assert (await flow.callback(ctx, tg(user), "check_sub"))[0].alert
    telegram.subscribed.add(("@kanal1", user))
    assert "подтверждена" in texts(await flow.callback(ctx, tg(user), "check_sub"))
    ok("majburiy obuna botda ham ishlaydi")

    mismatch = await sql(
        "SELECT u.id FROM users u LEFT JOIN transactions t ON t.user_id = u.id WHERE u.id = :i GROUP BY u.id "
        "HAVING u.balance - 2000000 <> COALESCE(SUM(t.amount), 0)", i=user)
    assert not mismatch
    print("\nBarcha bot sinovlari muvaffaqiyatli.")


asyncio.run(main())
