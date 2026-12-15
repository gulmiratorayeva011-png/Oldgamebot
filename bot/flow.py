"""Botning butun mantig'i (aiogram'dan mustaqil). bot/handlers.py javoblarni Telegramga yuboradi."""
import json
import secrets
from dataclasses import dataclass
from html import escape
from urllib.parse import quote

from bot import panel
from services import actions, admin, chatgames, games, promo, rewards, shop, users, wallet
from services.errors import AppError
from services.i18n import GUIDE, LANGS, THEMES, T, tr, variants

MENU = [["🎮 O'yinlar", "👤 Profil"], ["🎁 Kunlik bonus", "🎯 Vazifalar"], ["🛍 Do'kon", "💳 Achko sotib olish"], ["🏆 Reyting", "👥 Referal"],
        ["🎁 Promokod", "🆘 Support"], ["📖 Qo'llanma", "⚙️ Til va rang"]]
ACTIONS = dict(zip([label for row in MENU for label in row],
                   ["games", "profile", "bonus", "tasks", "shop", "buy", "top", "referral", "promo", "support", "guide", "settings"]))
ACTIONS["⚙️ Admin"] = "admin"
# Pastki tugmalar rangi (primary - ko'k, success - yashil, danger - qizil).
MENU_STYLES = [["success", "primary"], ["danger", "success"], ["danger", "success"], ["primary", "success"],
               ["danger", "primary"], ["success", "danger"]]
COMMANDS = {"profile": "profile", "balance": "balance", "games": "games", "top": "top", "referral": "referral",
            "shop": "shop", "help": "guide", "guide": "guide", "buy": "buy", "support": "support",
            "lang": "settings", "promo": "promo", "admin": "admin", "bonus": "bonus", "tasks": "tasks"}
COMMAND_LIST = [("start", "Boshlash"), ("profile", "Profil"), ("balance", "Balans"), ("games", "O'yinlar"),
                ("top", "Reyting"), ("referral", "Referal"), ("shop", "Do'kon"), ("buy", "Achko sotib olish"),
                ("promo", "Promokod"), ("bonus", "Kunlik bonus"), ("tasks", "Vazifalar"), ("support", "Support"), ("guide", "Qo'llanma"), ("lang", "Til va rang"),
                ("help", "Yordam")]
ARROWS = {3: "⬆️", 1: "⬅️", 2: "➡️", 4: "⬇️"}


@dataclass
class Reply:
    text: str = ""
    buttons: list | None = None    # [[(matn, "cb"|"app"|"url", qiymat)]]
    menu: list | None = None       # pastki klaviatura
    edit: bool = False             # bosilgan xabarni yangilash
    alert: str | None = None
    effect: str | None = None      # Telegram xabar animatsiyasi


def num(value) -> str:
    return f"{value:,}".replace(",", " ")


def app_url(ctx, tab: str = "home") -> str:
    return f"{ctx.settings.webapp_url}/app/?tab={tab}"


def menu(lang: str, is_admin: bool = False) -> list:
    rows = [[(tr(lang, label), style) for label, style in zip(row, styles)] for row, styles in zip(MENU, MENU_STYLES)]
    if is_admin:
        rows.append([(tr(lang, "⚙️ Admin"), "primary")])
    return rows


async def menu_for(ctx, user: dict) -> list:
    async with ctx.database.tx() as db:
        me = await admin.identity(db, ctx.settings, user["id"])
    return menu(user["lang"] or "uz", me is not None)


def style_of(button: tuple) -> str | None:
    """Inline tugma rangi. To'rtinchi element berilsa o'sha ishlatiladi."""
    if len(button) > 3:
        return button[3]
    label, kind, value = button[:3]
    if value == "noop":
        return None
    if label.startswith(("✅", "📱", "✍️")):
        return "success"
    if label.startswith(("❌", "⏹", "⛔", "🗑")) or value == "cancel":
        return "danger"
    return "primary"


def note(lang: str, row: dict) -> str:
    titles = {"referral": "Referal bonusi", "order": "Buyurtma", "refund": "Qaytarildi", "admin": "Admin",
              "topup": "Achko xaridi", "bonus": "Kunlik bonus", "task": "Vazifa mukofoti"}
    if row["kind"] in titles:
        return tr(lang, titles[row["kind"]])
    return row["note"]


async def set_state(ctx, user_id: int, state: str) -> None:
    async with ctx.database.tx() as db:
        await db.all("UPDATE users SET state = :s WHERE id = :i", s=state, i=user_id)


def language_picker() -> Reply:
    return Reply("🇺🇿 Tilni tanlang\n🇷🇺 Выберите язык\n🇬🇧 Choose a language",
                 [[(label, "cb", f"lang:{code}")] for code, label in LANGS.items()])


async def register(ctx, tg: dict, referrer: int | None = None) -> dict:
    async with ctx.database.tx() as db:
        user, _ = await users.upsert(db, ctx.settings, tg, referrer)
    return user


async def gate(ctx, user: dict) -> list[Reply] | None:
    """Majburiy obuna. Obuna bo'lsa referalni tasdiqlaydi."""
    lang = user["lang"] or "uz"
    async with ctx.database.tx() as db:
        missing = await users.missing_channels(db, ctx.telegram, user["id"])
        inviter = None if missing else await users.confirm_referral(db, user["id"])
        inviter_lang = await actions.lang_of(db, inviter) if inviter else "uz"
    if inviter:
        await ctx.telegram.send(inviter, tr(inviter_lang, "🎉 Yangi referal uchun achko qo'shildi!"))
    if missing:
        rows = [[(f"📢 {c['title']}", "url", c["url"])] for c in missing]
        rows.append([(tr(lang, "✅ Obuna bo'ldim"), "cb", "check_sub")])
        return [Reply(tr(lang, "Davom etish uchun kanallarga obuna bo'ling:"), rows)]
    return None


async def welcome(ctx, user: dict) -> list[Reply]:
    lang = user["lang"] or "uz"
    return [Reply(tr(lang, "👋 Salom, <b>{name}</b>!\n💰 Balans: <b>{balance}</b> achko\n\nPastdagi menyudan tanlang.",
                     name=escape(user["first_name"]), balance=num(user["balance"])), menu=await menu_for(ctx, user), effect="party"),
            Reply("✨", [[(tr(lang, "📱 Ilovani ochish"), "app", app_url(ctx))]])]


async def start(ctx, tg: dict, referrer: int | None = None) -> list[Reply]:
    user = await register(ctx, tg, referrer)
    if user["is_blocked"]:
        return [Reply(tr(user["lang"], "⛔ Siz bloklangansiz."))]
    await set_state(ctx, user["id"], "")
    if not user["lang"]:
        return [language_picker()]
    return await gate(ctx, user) or await welcome(ctx, user)


# ---------------- ekranlar ----------------
async def screen(ctx, user: dict, name: str) -> list[Reply]:
    uid, lang = user["id"], user["lang"] or "uz"
    if name == "guide":
        return [Reply(GUIDE[lang], [[(tr(lang, "📱 Ilovani ochish"), "app", app_url(ctx))]])]
    if name == "settings":
        return [Reply(tr(lang, "Tilni tanlang:"), [[(label, "cb", f"lang:{c}") for c, label in LANGS.items()]]),
                Reply(tr(lang, "🎨 Mini App rangini tanlang:"),
                      [[(("✓ " if c == user["theme"] else "") + label, "cb", f"theme:{c}")]
                       for c, label in THEMES.items()])]
    if name == "support":
        await set_state(ctx, uid, "support")
        return [Reply(tr(lang, "🆘 Savolingizni bitta xabar qilib yozing:"), [[(tr(lang, "Bekor qilish"), "cb", "cancel")]])]
    if name == "admin":
        return await panel.home(ctx, uid)

    blocked = await gate(ctx, user)
    if blocked:
        return blocked
    if name == "promo":
        await set_state(ctx, uid, "promo")
        return [Reply(tr(lang, "🎁 Promokodni yuboring:"), [[(tr(lang, "Bekor qilish"), "cb", "cancel")]])]
    if name in ("bonus", "tasks"):
        return await rewards_screen(ctx, uid, lang, name)
    async with ctx.database.tx() as db:
        user = await db.one("SELECT * FROM users WHERE id = :i", i=uid)
        if name == "balance":
            return [Reply(tr(lang, "💰 Balansingiz: <b>{balance}</b> achko", balance=num(user["balance"])))]
        if name == "profile":
            stats = await users.referral_stats(db, uid)
            text = tr(lang, "👤 <b>{name}</b>\n🆔 <code>{id}</code>\n💰 {balance} achko\n🏆 O'rin: {rank}\n👥 Referallar: {refs}",
                      name=escape(user["first_name"]), id=uid, balance=num(user["balance"]),
                      rank=await users.rank(db, uid), refs=stats["active"])
            text += "\n" + level_line(lang, await rewards.level(db, uid))
            return [Reply(text, [[(tr(lang, "📜 Achkolar tarixi"), "cb", "history"),
                                  (tr(lang, "📦 Buyurtmalarim"), "cb", "orders")],
                                 [(tr(lang, "📱 Ilovani ochish"), "app", app_url(ctx, "profile"))]])]
        if name == "games":
            items = await games.catalog(db, ctx.settings, uid)
            lines = [tr(lang, "{icon} {title}: bugun {today}/{limit}, rekord {best}", icon=g["icon"],
                        title=tr(lang, g["title"]), today=g["today"], limit=g["daily_limit"], best=g["best"]) for g in items]
            head = tr(lang, "🎮 <b>O'yinlar</b>\n👇 Chatda o'ynaladiganlar pastdagi tugmalarda, qolganlari ilovada.")
            return [Reply(head + "\n\n" + "\n".join(lines),
                          [[("🔢 2048", "cb", "g:new", "success"),
                            ("💣 " + tr(lang, "Minalar"), "cb", "mg:new:mines", "danger")],
                           [("⭕ " + tr(lang, "X-O"), "cb", "mg:new:xo", "primary")],
                           [(tr(lang, "📱 Ilovani ochish"), "app", app_url(ctx, "games"))]])]
        if name in ("top", "topref"):
            rows = await (users.top_balance(db, 10) if name == "top" else users.top_referrals(db, 10))
            medals = ["🥇", "🥈", "🥉"]
            lines = [f"{medals[i] if i < 3 else str(i + 1) + '.'} {escape(r['first_name'])} — {num(r['result'])}"
                     for i, r in enumerate(rows)]
            other = ("👥 Referal TOP", "topref") if name == "top" else ("💰 Achko TOP", "top")
            return [Reply(tr(lang, "🏆 <b>TOP 10</b>") + "\n\n" + ("\n".join(lines) or tr(lang, "Hozircha bo'sh.")),
                          [[(tr(lang, other[0]), "cb", other[1])]])]
        if name == "referral":
            stats = await users.referral_stats(db, uid)
            link = f"https://t.me/{ctx.telegram.bot_username}?start=ref_{uid}"
            text = tr(lang, "👥 <b>Do'stlarni taklif qiling</b>\nHar bir yangi do'st uchun <b>{reward}</b> achko.\n\n"
                            "🔗 <code>{link}</code>\n\nTaklif qilingan: {total}\nTasdiqlangan: {active}\nIshlangan: {earned} achko",
                      reward=await actions.setting(db, "referral_reward", "100"), link=link, total=stats["total"],
                      active=stats["active"], earned=num(stats["earned"]))
            share = "https://t.me/share/url?url=" + quote(link, safe="")
            return [Reply(text, [[(tr(lang, "📤 Do'stlarga yuborish"), "url", share)]])]
        if name == "shop":
            packs = [(f"⭐ {p['stars']} — {num(p['price'])}", "cb", f"buy:stars:{p['stars']}")
                     for p in shop.products()["stars"]]
            rows = [packs[i:i + 2] for i in range(0, len(packs), 2)]
            rows.append([(tr(lang, "💎 1 oylik Premium — {price}", price=num(shop.PREMIUM_PRICE)), "cb", "buy:premium:0")])
            return [Reply(tr(lang, "🛍 <b>Do'kon</b>\n1 Stars = 5000 achko. Paketni tanlang:"), rows)]
        if name == "buy":
            info = await actions.topup_info(db, uid)
            rows = [[(tr(lang, "{amount} achko — {price} so'm", amount=num(p["amount"]), price=num(p["price"])),
                      "cb", f"tb:{p['amount']}")] for p in info["packs"]]
            return [Reply(tr(lang, "💳 <b>Achko sotib olish</b>\nPaketni tanlang:"), rows)]
        if name == "history":
            rows = await wallet.history(db, uid, 15)
            lines = [f"{'+' if r['amount'] > 0 else ''}{num(r['amount'])} — {escape(note(lang, r))}" for r in rows]
            return [Reply("\n".join(lines) or tr(lang, "Hozircha bo'sh."))]
        if name == "orders":
            rows = await shop.mine(db, uid)
            lines = [f"#{o['id']} · {escape(tr(lang, shop.title(o)))} · @{escape(o['target_username'])} · "
                     f"{tr(lang, shop.STATUSES[o['status']])}" for o in rows[:15]]
            return [Reply("\n".join(lines) or tr(lang, "Hozircha bo'sh."))]
    return [Reply(tr(lang, "Menyudan tanlang."), menu=await menu_for(ctx, user))]


# ---------------- bonus va vazifalar ----------------
def level_line(lang: str, level: dict) -> str:
    bar = "▰" * (level["percent"] // 10) + "▱" * (10 - level["percent"] // 10)
    goal = f" {num(level['total'])}/{num(level['next'])}" if level["next"] else ""
    return f"{level['icon']} {tr(lang, level['name'])}\n{bar}{goal}"


async def rewards_screen(ctx, uid: int, lang: str, name: str) -> list[Reply]:
    async with ctx.database.tx() as db:
        data = await rewards.status(db, ctx.settings, uid)
    if name == "bonus":
        b = data["bonus"]
        days = []
        for i, amount in enumerate(b["amounts"]):
            mark = "✅" if i < b["day"] or (i == b["day"] and b["claimed"]) else "👉" if i == b["day"] else "🔒"
            days.append(f"{mark} {tr(lang, '{n}-kun', n=i + 1)}: {amount}")
        text = tr(lang, "🎁 <b>Kunlik bonus</b>\nHar kuni kiring, mukofot oshib boradi. Bir kun o'tkazsangiz boshidan.")
        button = ((tr(lang, "✅ Bugun olindi"), "cb", "noop") if b["claimed"]
                  else (tr(lang, "🎁 Olish: +{n}", n=b["amount"]), "cb", "bonus:claim", "success"))
        return [Reply(text + "\n\n" + "\n".join(days), [[button]])]
    lines, rows = [], []
    for task in data["tasks"]:
        mark = "✅" if task["claimed"] else "🎁" if task["ready"] else "⏳"
        lines.append(f"{mark} {tr(lang, task['title'])} — {task['progress']}/{task['target']} (+{task['reward']})")
        if task["ready"] and not task["claimed"]:
            rows.append([(tr(lang, "🎁 Olish: +{n}", n=task["reward"]), "cb", f"task:{task['key']}", "success")])
    rows.append([(tr(lang, "🎮 O'yinlar"), "cb", "games")])
    return [Reply(tr(lang, "🎯 <b>Kunlik vazifalar</b>") + "\n\n" + "\n".join(lines), rows)]


async def claim(ctx, user: dict, kind: str, key: str = "") -> list[Reply]:
    uid, lang = user["id"], user["lang"] or "uz"
    await users.require_subscription(ctx.database, ctx.telegram, uid)
    async with ctx.database.tx() as db:
        result = await (rewards.claim_bonus(db, ctx.settings, uid) if kind == "bonus"
                        else rewards.claim_task(db, ctx.settings, uid, key))
    return [Reply(tr(lang, "🎉 +{reward} achko! Balans: {balance}", reward=num(result["reward"]),
                     balance=num(result["balance"])), effect="party")]


# ---------------- 2048 chatda ----------------
def board(lang: str, sid: str, score: int, cells: list) -> Reply:
    def tile(v):
        return (str(v) if v else "·", "cb", "noop",
                None if not v else "primary" if v < 16 else "success" if v < 128 else "danger")
    rows = [[tile(v) for v in cells[i:i + 4]] for i in range(0, 16, 4)]
    rows.append([(ARROWS[3], "cb", f"g:m:{sid}:3")])
    rows.append([(ARROWS[d], "cb", f"g:m:{sid}:{d}") for d in (1, 4, 2)])
    rows.append([(tr(lang, "⏹ Yakunlash"), "cb", f"g:end:{sid}")])
    return Reply(tr(lang, "🔢 <b>2048</b>\nNatija: <b>{score}</b>", score=num(score)), rows, edit=True)


async def game_2048(ctx, user: dict, data: str) -> list[Reply]:
    uid, lang = user["id"], user["lang"] or "uz"
    await users.require_subscription(ctx.database, ctx.telegram, uid)
    parts = data.split(":")
    if parts[1] == "new":
        async with ctx.database.tx() as db:
            session = await games.start(db, ctx.settings, uid, "2048")
            await db.all("UPDATE game_sessions SET chat_inputs = :v WHERE id = :i", v="[]", i=session["session"])
        state = await games.replay({"game": "2048", "seed": session["seed"], "ticks": 0, "inputs": []})
        reply = board(lang, session["session"], 0, state["cells"])
        reply.edit = False
        return [reply]
    sid = parts[2]
    async with ctx.database.tx() as db:
        session = await db.one("SELECT * FROM game_sessions WHERE id = :i AND user_id = :u", i=sid, u=uid)
    if not session or session["chat_inputs"] is None:
        raise AppError("Seans topilmadi.")
    if session["status"] != "started":
        raise AppError("Bu seans allaqachon yakunlangan.")
    moves = json.loads(session["chat_inputs"])
    over = parts[1] == "end"
    if parts[1] == "m" and parts[3] in ("1", "2", "3", "4"):
        moves.append([len(moves), int(parts[3])])
        state = await games.replay({"game": "2048", "seed": session["seed"], "ticks": len(moves), "inputs": moves})
        async with ctx.database.tx() as db:
            saved = await db.one("UPDATE game_sessions SET chat_inputs = :v WHERE id = :i AND chat_inputs = :old "
                                 "RETURNING id", v=json.dumps(moves), i=sid, old=session["chat_inputs"])
        if not saved:        # bir vaqtda ikki marta bosildi
            return []
        over = state["over"]
        if not over:
            return [board(lang, sid, state["score"], state["cells"])]
    result = await games.finish(ctx.database, ctx.settings, uid, sid, len(moves), moves)
    text = tr(lang, "🏁 O'yin tugadi. Natija: <b>{score}</b>\nMukofot: +{reward} achko\nBalans: {balance}",
              score=num(result["score"]), reward=num(result["reward"]), balance=num(result["balance"]))
    return [Reply(text, [[(tr(lang, "↻ Qayta boshlash"), "cb", "g:new")]], edit=True)]


# ---------------- Minalar va X-O ----------------
def chat_board(lang: str, game: str, sid: str, state: dict) -> Reply:
    if game == "xo":
        marks = {0: ("·", None), 1: ("❌", "primary"), 2: ("⭕", "danger")}
        rows = [[(marks[v][0], "cb", f"mg:{sid}:{i + j}", marks[v][1]) for j, v in enumerate(state["cells"][i:i + 3])]
                for i in range(0, 9, 3)]
        text = tr(lang, "⭕ <b>X-O</b>\nSiz ❌, bot ⭕. Yutsangiz achko olasiz.")
    else:
        def cell(k):
            if k in state["open"]:
                n = chatgames.near(state, k)
                return (str(n) if n else "▫️", "cb", "noop", "success" if not n else "primary")
            if state["over"] and k in state["mines"]:
                return ("💣", "cb", "noop", "danger")
            return ("⬜", "cb", "noop" if state["over"] else f"mg:{sid}:{k}", None)
        size = chatgames.SIZE
        rows = [[cell(y * size + x) for x in range(size)] for y in range(size)]
        text = tr(lang, "💣 <b>Minalar</b>\nKatakni oching, minaga tushmang. Ochildi: <b>{score}</b>/{total}",
                  score=len(state["open"]), total=chatgames.SAFE)
    return Reply(text, rows, edit=True)


async def chat_game(ctx, user: dict, data: str) -> list[Reply]:
    uid, lang = user["id"], user["lang"] or "uz"
    await users.require_subscription(ctx.database, ctx.telegram, uid)
    parts = data.split(":")
    if parts[1] == "new":
        game = parts[2]
        if game not in ("mines", "xo"):
            return []
        state = chatgames.new(game)
        async with ctx.database.tx() as db:
            session = await games.start(db, ctx.settings, uid, game)
            await db.all("UPDATE game_sessions SET chat_inputs = :v WHERE id = :i",
                         v=json.dumps(state), i=session["session"])
        sid = session["session"]
        reply = chat_board(lang, game, sid, state)
        reply.edit = False
        reply.buttons.append([(tr(lang, "⏹ Yakunlash"), "cb", f"mg:{sid}:end")])
        return [reply]
    sid, move = parts[1], parts[2]
    async with ctx.database.tx() as db:
        session = await db.one("SELECT * FROM game_sessions WHERE id = :i AND user_id = :u", i=sid, u=uid)
    if not session or session["game"] not in ("mines", "xo") or session["chat_inputs"] is None:
        raise AppError("Seans topilmadi.")
    if session["status"] != "started":
        raise AppError("Bu seans allaqachon yakunlangan.")
    game, state = session["game"], json.loads(session["chat_inputs"])
    if move != "end":
        if not move.isdigit() or not chatgames.press(game, state, int(move)):
            return []
        async with ctx.database.tx() as db:
            saved = await db.one("UPDATE game_sessions SET chat_inputs = :v WHERE id = :i AND chat_inputs = :old "
                                 "RETURNING id", v=json.dumps(state), i=sid, old=session["chat_inputs"])
        if not saved:        # bir vaqtda ikki marta bosildi
            return []
        if not state["over"]:
            reply = chat_board(lang, game, sid, state)
            reply.buttons.append([(tr(lang, "⏹ Yakunlash"), "cb", f"mg:{sid}:end")])
            return [reply]
    result = await games.award(ctx.database, ctx.settings, uid, session, chatgames.score(game, state))
    outcome = {"win": "🎉 Yutdingiz!", "lose": "💥 Mina!" if game == "mines" else "😅 Bot yutdi.", "draw": "🤝 Durang."}
    text = tr(lang, "🏁 O'yin tugadi. Natija: <b>{score}</b>\nMukofot: +{reward} achko\nBalans: {balance}",
              score=num(result["score"]), reward=num(result["reward"]), balance=num(result["balance"]))
    if state["over"]:
        text = tr(lang, outcome[state["over"]]) + "\n" + text
    reply = chat_board(lang, game, sid, {**state, "over": state["over"] or "stop"})
    reply.buttons = [[(b[0], "cb", "noop", b[3]) for b in row] for row in reply.buttons]
    reply.buttons.append([(tr(lang, "↻ Qayta boshlash"), "cb", f"mg:new:{game}", "success")])
    reply.text = text
    if state["over"] == "win":
        return [reply, Reply("🏆", effect="party")]
    return [reply]


# ---------------- kiruvchi hodisalar ----------------
async def order_button(ctx, uid: int, value: str) -> list[Reply]:
    """Buyurtmani botning o'zida boshqarish. ask - tasdiqlash so'rash, keep - ortga."""
    await actions.require_perm(ctx, uid, "orders")
    parts = value.split(":")
    action, oid = parts[0], int(parts[-1])
    status = parts[1] if action == "ask" else action
    error = None
    if action in ("done", "cancelled", "processing"):
        try:
            result = await actions.set_order_status(ctx, uid, oid, action)
            if result["channel"] is False:
                error = "Saqlandi, lekin buyurtma kanaliga yuborilmadi. Bot kanalda adminligini tekshiring."
        except AppError as exc:
            error = exc.message
    async with ctx.database.tx() as db:
        order = await db.one("SELECT * FROM orders WHERE id = :i", i=oid)
    if not order:
        raise AppError("Buyurtma topilmadi.", 404)
    buttons = actions.order_buttons(order)
    if action == "ask" and buttons and status in ("done", "cancelled"):
        question = "✅ Bajarildi deb belgilansinmi?" if status == "done" else "❌ Rad etilsinmi? Achko qaytariladi."
        buttons = [[("Ha", "cb", f"ord:{status}:{oid}", "success" if status == "done" else "danger"),
                    ("Yo'q", "cb", f"ord:keep:{oid}", "primary")]]
        return [Reply(escape(actions.order_card(order)) + "\n\n" + question, buttons, edit=True)]
    replies = [Reply(escape(actions.order_card(order)), buttons, edit=True)]
    if error:
        replies.append(Reply(alert=error))
    return replies


def _guard(func):
    async def wrapper(ctx, tg: dict, *args) -> list[Reply]:
        user = await register(ctx, tg)
        lang = user["lang"] or "uz"
        if user["is_blocked"]:
            return [Reply(tr(lang, "⛔ Siz bloklangansiz."))]
        try:
            return await func(ctx, user, *args)
        except AppError as exc:
            return [Reply(tr(lang, exc.message))]
    return wrapper


@_guard
async def command(ctx, user: dict, name: str) -> list[Reply]:
    await set_state(ctx, user["id"], "")
    return await screen(ctx, user, COMMANDS[name])


@_guard
async def text(ctx, user: dict, message: str) -> list[Reply]:
    uid, lang, state = user["id"], user["lang"] or "uz", user["state"]
    for label, name in ACTIONS.items():
        if message in variants(label):
            await set_state(ctx, uid, "")
            return await screen(ctx, user, name)
    if state.startswith("adm:"):
        return await panel.on_text(ctx, uid, state, message)
    if state == "support":
        await actions.support_send(ctx, uid, message)
        await set_state(ctx, uid, "")
        return [Reply(tr(lang, "✅ Xabaringiz yuborildi. Javob shu botga keladi."))]
    if state.startswith("reply:"):
        await actions.require_perm(ctx, uid, "support")
        await actions.support_reply(ctx, uid, int(state[6:]), message)
        await set_state(ctx, uid, "")
        return [Reply("✅ Javob yuborildi.")]
    if state == "promo":
        await set_state(ctx, uid, "")
        await users.require_subscription(ctx.database, ctx.telegram, uid)
        async with ctx.database.tx() as db:
            result = await promo.redeem(db, ctx.settings, uid, message)
        return [Reply(tr(lang, "🎉 +{reward} achko! Balans: {balance}", reward=num(result["reward"]),
                         balance=num(result["balance"])))]
    if state.startswith("order:"):
        _, kind, stars, request_id = state.split(":")
        order = await actions.create_order(ctx, uid, kind, int(stars), message, request_id)
        await set_state(ctx, uid, "")
        return [Reply(tr(lang, "✅ Buyurtma #{id} qabul qilindi. Bajarilganda xabar beramiz.", id=order["id"]))]
    return [Reply(tr(lang, "Menyudan tanlang."), menu=await menu_for(ctx, user))]


@_guard
async def photo(ctx, user: dict, file_id: str, unique_id: str, caption: str = "") -> list[Reply]:
    uid, lang = user["id"], user["lang"] or "uz"
    if user["state"] == "adm:cast":
        return await panel.on_text(ctx, uid, user["state"], caption, file_id)
    async with ctx.database.tx() as db:
        waiting = await db.one("SELECT id FROM topups WHERE user_id = :u AND status = 'waiting'", u=uid)
        me = await admin.identity(db, ctx.settings, uid)
    if not waiting and me and "broadcast" in me["perms"]:
        return [Reply(f"Rasm ID (admin panelga nusxalang):\n<code>{escape(file_id)}</code>")]
    await actions.submit_receipt(ctx, uid, file_id, unique_id)
    return [Reply(tr(lang, "✅ Chek qabul qilindi. Admin tekshirgach xabar beramiz."))]


@_guard
async def callback(ctx, user: dict, data: str) -> list[Reply]:
    uid, lang = user["id"], user["lang"] or "uz"
    kind, _, value = data.partition(":")
    if kind == "lang" and value in LANGS:
        await actions.set_prefs(ctx, uid, lang=value)
        user["lang"] = value
        head = [Reply(tr(value, "✅ Til saqlandi."), edit=True)]
        return head + (await gate(ctx, user) or await welcome(ctx, user))
    if kind == "theme" and value in THEMES:
        await actions.set_prefs(ctx, uid, theme=value)
        return [Reply(tr(lang, "✅ Rang saqlandi."), [[(tr(lang, "📱 Ilovani ochish"), "app", app_url(ctx))]], edit=True)]
    if data == "check_sub":
        blocked = await gate(ctx, user)
        if blocked:
            return [Reply(alert=tr(lang, "Hali barcha kanallarga obuna bo'lmadingiz."))]
        return [Reply(tr(lang, "✅ Obuna tasdiqlandi."), edit=True)] + await welcome(ctx, user)
    if data == "cancel":
        await set_state(ctx, uid, "")
        async with ctx.database.tx() as db:
            await db.all("UPDATE users SET draft = '' WHERE id = :i", i=uid)
        return [Reply(tr(lang, "Bekor qilindi."), edit=True)]
    if data in ("history", "orders", "top", "topref"):
        return await screen(ctx, user, data)
    if data == "bonus:claim":
        return await claim(ctx, user, "bonus")
    if kind == "task":
        return await claim(ctx, user, "task", value)
    if data == "games":
        return await screen(ctx, user, "games")
    if data.startswith("g:"):
        return await game_2048(ctx, user, data)
    if data.startswith("mg:"):
        return await chat_game(ctx, user, data)
    if kind == "a" and value:
        return await panel.callback(ctx, uid, data)
    if kind == "ord":
        return await order_button(ctx, uid, value)
    if kind == "buy":
        product, _, stars = value.partition(":")
        if product not in ("stars", "premium") or not stars.isdigit():
            return []
        blocked = await gate(ctx, user)
        if blocked:
            return blocked
        await set_state(ctx, uid, f"order:{product}:{int(stars)}:{secrets.token_hex(6)}")
        name = f"{int(stars)} Stars" if product == "stars" else tr(lang, "1 oylik Telegram Premium")
        return [Reply(tr(lang, "{product} kimga? Username yuboring (masalan @foydalanuvchi):", product=name),
                      [[(tr(lang, "Bekor qilish"), "cb", "cancel")]])]
    if kind == "tb" and value.isdigit():
        item = await actions.create_topup(ctx, uid, int(value))
        await set_state(ctx, uid, "")
        return [Reply(await actions.payment_text(ctx, uid, item))]
    if kind == "tp":
        await actions.require_perm(ctx, uid, "topup")
        verdict, _, topup_id = value.partition(":")
        await actions.decide_topup(ctx, uid, int(topup_id), verdict == "ok")
        return [Reply(alert="✅ Tasdiqlandi" if verdict == "ok" else "❌ Rad etildi")]
    if kind == "sup" and value.isdigit():
        await actions.require_perm(ctx, uid, "support")
        await set_state(ctx, uid, f"reply:{value}")
        return [Reply(f"{value} uchun javobni yozing:", [[("Bekor qilish", "cb", "cancel")]])]
    return []
