"""Botning o'zi (tillar, menyu, to'lov, support, kanal, 2048). Ishga tushirish: python -m tests.test_flow"""
import asyncio
import json
import random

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
    assert "Привет" in texts(replies) and replies[1].menu[0] == [("🎮 Игры", "success"), ("👤 Профиль", "primary")]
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

    await sql("DELETE FROM channels")

    # ---- ranglar ----
    menu = (await flow.command(ctx, tg(boss), "admin"))
    assert flow.menu("uz", True)[-1] == [("⚙️ Admin", "primary")] and len(flow.menu("uz")) == 6
    assert {style for row in flow.menu("uz") for _, style in row} == {"primary", "success", "danger"}
    assert flow.style_of(("❌ Rad etish", "cb", "x")) == "danger" and flow.style_of(("·", "cb", "noop")) is None
    ok("rangli tugmalar")

    # ---- kunlik bonus va vazifalar botda ----
    gift = 12
    await flow.start(ctx, tg(gift))
    await flow.callback(ctx, tg(gift), "lang:uz")

    async def gift_balance():
        return (await sql("SELECT balance FROM users WHERE id = :i", i=gift))[0]["balance"]
    replies = await flow.text(ctx, tg(gift), "🎁 Kunlik bonus")
    assert "bonus:claim" in data_buttons(replies)
    replies = await flow.callback(ctx, tg(gift), "bonus:claim")
    assert any(r.effect == "party" for r in replies), texts(replies)
    assert await gift_balance() == 20
    await flow.callback(ctx, tg(gift), "bonus:claim")
    assert await gift_balance() == 20
    assert "0/3" in texts(await flow.command(ctx, tg(gift), "tasks"))
    await flow.callback(ctx, tg(gift), "task:play")
    assert await gift_balance() == 20
    assert "Bronza" in texts(await flow.text(ctx, tg(gift), "👤 Profil"))
    ok("kunlik bonus kuniga bir marta, bajarilmagan vazifa to'lanmaydi, daraja ko'rinadi")

    # ---- buyurtma tugmalari botda ----
    async def new_order(rid):
        await call(user, "POST", "/api/orders", {"kind": "stars", "stars": 50, "username": "dostim", "request_id": rid})
        oid = (await sql("SELECT MAX(id) AS m FROM orders"))[0]["m"]
        note = [m for m in telegram.messages if m[0] == boss and f"Buyurtma #{oid}" in m[1]][-1]
        return oid, [b for row in note[2]["buttons"] for b in row]

    async def money():
        return (await sql("SELECT balance FROM users WHERE id = :i", i=user))[0]["balance"]

    oid, buttons = await new_order("panel-order-1")
    assert [b[0] for b in buttons] == ["✅ Bajarildi", "⏳ Kutilmoqda", "❌ Rad etildi"]
    assert [b[3] for b in buttons] == ["success", "primary", "danger"]
    assert "Ruxsat" in texts(await flow.callback(ctx, tg(friend), f"ord:processing:{oid}"))
    reply = (await flow.callback(ctx, tg(boss), f"ord:processing:{oid}"))[0]
    assert reply.edit and "Holat: Kutilmoqda" in reply.text and len(data_buttons([reply])) == 2
    reply = (await flow.callback(ctx, tg(boss), f"ord:ask:done:{oid}"))[0]
    assert data_buttons([reply]) == [f"ord:done:{oid}", f"ord:keep:{oid}"]
    assert "Holat: Kutilmoqda" in (await flow.callback(ctx, tg(boss), f"ord:keep:{oid}"))[0].text
    reply = (await flow.callback(ctx, tg(boss), f"ord:done:{oid}"))[0]
    assert "Holat: Bajarildi" in reply.text and not reply.buttons
    assert (await flow.callback(ctx, tg(boss), f"ord:cancelled:{oid}"))[-1].alert
    oid, _ = await new_order("panel-order-2")
    before = await money()
    await flow.callback(ctx, tg(boss), f"ord:cancelled:{oid}")
    await flow.callback(ctx, tg(boss), f"ord:cancelled:{oid}")
    assert await money() == before + 250000
    ok("buyurtma: botning o'zida Bajarildi / Kutilmoqda / Rad etildi, achko bir marta qaytadi")

    # ---- admin panel botning o'zida ----
    async def press(data, uid=boss):
        return await flow.callback(ctx, tg(uid), data)

    async def say(message, uid=boss):
        return await flow.text(ctx, tg(uid), message)

    await flow.command(ctx, tg(boss), "admin")
    for data in ("a:home", "a:stats", "a:ord:pending", "a:ord:done", "a:pay", "a:sup", f"a:sup:{user}", "a:pr", "a:ch",
                 "a:gm", "a:gm:tetris", "a:ad", "a:set", "a:log", "a:bk"):
        replies = await press(data)
        assert replies and "Ruxsat" not in texts(replies), (data, texts(replies))
    for data in ("a:home", "a:stats", "a:usr", "a:cast", "a:ad", "a:bk", "a:set:card_number", f"a:u:{user}:add"):
        assert "Ruxsat" in texts(await press(data, friend)), data
    await press("a:usr")
    assert str(user) in texts(await say(f"@user{user}"))
    before = await money()
    await press(f"a:u:{user}:add")
    assert "Musbat" in texts(await say("abc"))
    await say("500")
    await say("500")
    assert await money() == before + 500
    await press(f"a:u:{user}:sub")
    await say("200")
    assert await money() == before + 300
    await press(f"a:u:{user}:blk")
    assert "заблок" in texts(await say("👤 Профиль", user))
    await press(f"a:u:{user}:unblk")
    await press("a:pr:add")
    assert "YANGI" in texts(await say("yangi 50 3 7"))
    pid = (await sql("SELECT id FROM promocodes WHERE code = 'YANGI'"))[0]["id"]
    assert "⚪" in texts(await press(f"a:pr:t:{pid}"))
    assert "YANGI" not in texts(await press(f"a:pr:d:{pid}"))
    await press("a:ch:add")
    assert "Yangi kanal" in texts(await say("@yangikanal Yangi kanal"))
    cid = (await sql("SELECT id FROM channels"))[0]["id"]
    await press(f"a:ch:d:{cid}")
    assert not await sql("SELECT id FROM channels")
    await press("a:gm:snake:t")
    assert not (await sql("SELECT enabled FROM games WHERE slug = 'snake'"))[0]["enabled"]
    await press("a:gm:snake:t")
    await press("a:gm:snake:e")
    await say("2 3 90")
    assert (await sql("SELECT daily_limit FROM games WHERE slug = 'snake'"))[0]["daily_limit"] == 90
    await press("a:ad:add")
    assert "operator" in texts(await say(f"{friend} operator"))
    assert "Ruxsat" not in texts(await press("a:ord:pending", friend))
    assert "Ruxsat" in texts(await press("a:ad", friend))
    await press(f"a:ad:d:{friend}")
    assert "Ruxsat" in texts(await press("a:ord:pending", friend))
    for key, value in (("card_holder", "Vali"), ("referral_reward", "150")):
        await press(f"a:set:{key}")
        assert value in texts(await say(value))
    await press("a:set:card_number")
    assert "16" in texts(await say("123"))
    await press("cancel")
    await press("a:cast")
    preview = await say("Yangilik!\nOchish | https://t.me/x")
    go = data_buttons(preview)[0]
    assert telegram.messages[-1][1] == "Yangilik!" and telegram.messages[-1][2]["button_text"] == "Ochish"
    assert "boshlandi" in texts(await press(go))
    await asyncio.gather(*ctx.tasks)
    assert "Qoralama" in texts(await press(go))
    await press("a:cast")
    old = data_buttons(await flow.photo(ctx, tg(boss), "pic", "pic1", "Rasmli"))[0]
    await press("cancel")
    assert "Qoralama" in texts(await press(old))
    ok("admin panel to'liq botda: qidirish, achko, blok, promo, kanal, o'yin, admin, sozlama, xabar, ruxsatlar")

    # ---- yangi chat o'yinlari ----
    await sql("UPDATE users SET lang = 'uz' WHERE id = :i", i=user)
    replies = await press("g:new", user)
    replies = await press("mg:new:mines", user)
    cells = [d for d in data_buttons(replies) if d.startswith("mg:") and not d.endswith("end")]
    assert len(cells) == 36
    sid = cells[0].split(":")[1]
    replies = await press(cells[14], user)
    state = json.loads((await sql("SELECT chat_inputs FROM game_sessions WHERE id = :i", i=sid))[0]["chat_inputs"])
    assert len(state["mines"]) == 6 and 14 in state["open"] and 14 not in state["mines"]
    assert "💣" not in [b[0] for row in replies[0].buttons for b in row]
    before = await money()
    if not state["over"]:
        replies = await press(f"mg:{sid}:{state['mines'][0]}", user)
    assert "O'yin tugadi" in texts(replies) and "💣" in [b[0] for row in replies[0].buttons for b in row]
    assert await money() == before + len(state["open"]) * 2
    assert "allaqachon" in texts(await press(f"mg:{sid}:end", user))
    wins = 0
    for _ in range(40):
        replies = await press("mg:new:xo", user)
        assert len(data_buttons(replies)) == 10
        while any(d.endswith(tuple(f":{i}" for i in range(9))) for d in data_buttons(replies)):
            free = [d for d in data_buttons(replies) if d.startswith("mg:") and d.split(":")[2].isdigit()]
            replies = await press(random.choice(free), user) or replies
        wins += "Yutdingiz" in texts(replies)
    total = (await sql("SELECT COALESCE(SUM(reward), 0) AS s FROM scores WHERE game = 'xo'"))[0]["s"]
    assert wins and total == min(200, wins * 20), (wins, total)
    codes = (await call(user, "GET", "/api/games"))
    assert len(codes) == 14 and not {"mines", "xo"} & {g["slug"] for g in codes}
    ok(f"Minalar va X-O chatda (X-O da {wins}/40 yutuq), mina joylari yashirin, kunlik limit")

    mismatch = await sql(
        "SELECT u.id FROM users u LEFT JOIN transactions t ON t.user_id = u.id WHERE u.id = :i GROUP BY u.id "
        "HAVING u.balance - 2000000 <> COALESCE(SUM(t.amount), 0)", i=user)
    assert not mismatch
    print("\nBarcha bot sinovlari muvaffaqiyatli.")


asyncio.run(main())
