"""Botning o'zidagi admin panel (Mini App'ga kirmasdan). Barcha amallar api.call orqali: ruxsatlar bir xil."""
import json
import re
import secrets
from datetime import timedelta
from html import escape

from backend import api
from services import actions, admin, shop
from services.errors import AppError

SETTINGS = {  # kalit: (nom, kerakli ruxsat, so'rov matni)
    "card_number": ("💳 Karta raqami", "super", "16 xonali karta raqamini yuboring:"),
    "card_holder": ("👤 Karta egasi", "super", "Karta egasining ismini yuboring:"),
    "topup_packs": ("💰 Achko paketlari", "super", "Paketlarni yuboring (achko:so'm), masalan:\n25000:1000,50000:2000"),
    "order_chat": ("📢 Buyurtma kanali", "super", "@kanal yoki -100... yuboring (bot kanalda admin bo'lsin):"),
    "referral_reward": ("👥 Referal mukofoti", "games", "Referal uchun necha achko? Son yuboring:"),
    "announce_chat": ("🎁 Promo e'lon kanali", "games", "@kanal yuboring:"),
    "daily_bonus": ("📅 Kunlik bonus", "games", "1-kundan boshlab achkolar, masalan 20,30,40,50,60,70,100:"),
    "task_rewards": ("🎯 Vazifa mukofotlari", "games", "3 ta vazifa uchun achko, masalan 20,30,50:"),
}
MENU = [("📊 Statistika", "stats", "a:stats", "primary"), ("🛒 Buyurtmalar", "orders", "a:ord:pending", "success"),
        ("💳 To'lovlar", "topup", "a:pay", "success"), ("🆘 Support", "support", "a:sup", "danger"),
        ("👥 Foydalanuvchilar", "users", "a:usr", "primary"), ("📣 Xabar yuborish", "broadcast", "a:cast", "danger"),
        ("🎁 Promokodlar", "promo", "a:pr", "success"), ("📢 Kanallar", "channels", "a:ch", "primary"),
        ("🎮 O'yinlar", "games", "a:gm", "primary"), ("👮 Adminlar", "super", "a:ad", "danger"),
        ("⚙️ Sozlamalar", "games", "a:set", "primary"), ("📜 Jurnal", "logs", "a:log", "primary"),
        ("💾 Backup", "super", "a:bk", "success")]


def Reply(*args, **kwargs):
    from bot.flow import Reply as R
    return R(*args, **kwargs)


def back(to: str = "a:home") -> list:
    return [("⬅️ Orqaga", "cb", to, "primary")]


def when(value) -> str:
    return value.strftime("%d.%m %H:%M")


async def identity(ctx, uid: int) -> dict:
    async with ctx.database.tx() as db:
        me = await admin.identity(db, ctx.settings, uid)
    if not me:
        raise AppError("Ruxsat yo'q.", 403)
    return me


async def need(ctx, uid: int, perm: str) -> dict:
    me = await identity(ctx, uid)
    if not api.allowed(me, perm):
        raise AppError("Ruxsat yo'q.", 403)
    return me


async def ask(ctx, uid: int, perm: str, state: str, text: str) -> list:
    from bot.flow import set_state
    await need(ctx, uid, perm)
    await set_state(ctx, uid, state)
    return [Reply(text, [[("Bekor qilish", "cb", "cancel", "danger")]])]


async def home(ctx, uid: int, edit: bool = False) -> list:
    me = await identity(ctx, uid)
    buttons = [(label, "cb", data, style) for label, perm, data, style in MENU if api.allowed(me, perm)]
    rows = [buttons[i:i + 2] for i in range(0, len(buttons), 2)]
    rows.append([("📱 Web admin panel", "app", f"{ctx.settings.webapp_url}/admin/", "primary")])
    return [Reply(f"⚙️ <b>Admin panel</b>\nRolingiz: {me['role']}", rows, edit=edit)]


# ---------------- ro'yxatlar ----------------
async def orders(ctx, uid: int, status: str) -> list:
    rows = await api.call(ctx, uid, "GET", "/api/admin/orders", query={"status": status})
    tabs = [(("• " if k == status else "") + v, "cb", f"a:ord:{k}", "success" if k == status else "primary")
            for k, v in shop.STATUSES.items()]
    head = Reply(f"🛒 <b>{shop.STATUSES.get(status, '')}</b> buyurtmalar: {len(rows)}",
                 [tabs[:2], tabs[2:], back()], edit=True)
    if status in ("pending", "processing"):     # tugmali kartalar
        return [head] + [Reply(escape(actions.order_card(o)), actions.order_buttons(o)) for o in rows[:8]]
    head.text += "".join(f"\n#{o['id']} {shop.title(o)} → @{escape(o['target_username'])} ({when(o['created_at'])})"
                         for o in rows[:30])
    return [head]


async def payments(ctx, uid: int) -> list:
    rows = await api.call(ctx, uid, "GET", "/api/admin/topups", query={"status": "review"})
    out = [Reply(f"💳 Tekshiruvdagi to'lovlar: {len(rows)}\nPul kartaga tushganini tekshirib tasdiqlang.",
                 [back()], edit=True)]
    for t in rows[:8]:
        out.append(Reply(f"#{t['id']} · {escape(t['first_name'])} ({t['user_id']})\n{t['price']} so'm → {t['amount']} achko",
                         [[("🧾 Chek", "cb", f"a:rc:{t['id']}", "primary")],
                          [("✅ Tasdiqlash", "cb", f"tp:ok:{t['id']}", "success"),
                           ("❌ Rad etish", "cb", f"tp:no:{t['id']}", "danger")]]))
    return out


async def support(ctx, uid: int) -> list:
    rows = await api.call(ctx, uid, "GET", "/api/admin/support")
    buttons = [[(f"{'✅' if m['from_admin'] else '🔴'} {m['first_name'][:20]}: {m['body'][:25]}", "cb",
                 f"a:sup:{m['user_id']}", "primary" if m["from_admin"] else "danger")] for m in rows[:20]]
    return [Reply("🆘 Murojaatlar (🔴 - javob kutyapti)" if rows else "Murojaat yo'q.", buttons + [back()], edit=True)]


async def thread(ctx, uid: int, target: int) -> list:
    rows = await api.call(ctx, uid, "GET", f"/api/admin/support/{target}")
    text = "\n\n".join(f"<b>{'Admin' if m['from_admin'] else target}</b> {when(m['created_at'])}\n{escape(m['body'][:300])}"
                       for m in rows[-10:])
    return [Reply(text or "Bo'sh.", [[("✍️ Javob yozish", "cb", f"sup:{target}", "success")], back("a:sup")], edit=True)]


async def user_card(ctx, uid: int, target: int, edit: bool = False) -> list:
    d = await api.call(ctx, uid, "GET", f"/api/admin/users/{target}")
    u, me = d["user"], await identity(ctx, uid)
    text = (f"👤 <b>{escape(u['first_name'])}</b> {('@' + escape(u['username'])) if u['username'] else ''}\n"
            f"🆔 <code>{u['id']}</code>\n💰 {u['balance']} achko\n👥 Referal: {d['referrals']['active']}\n"
            f"🛒 Buyurtma: {len(d['orders'])}\n{'⛔ Bloklangan' if u['is_blocked'] else '✅ Faol'}")
    rows = []
    if api.allowed(me, "balance"):
        rows.append([("➕ Achko qo'shish", "cb", f"a:u:{target}:add", "success"),
                     ("➖ Ayirish", "cb", f"a:u:{target}:sub", "danger")])
    if api.allowed(me, "block"):
        rows.append([("✅ Blokdan ochish", "cb", f"a:u:{target}:unblk", "success") if u["is_blocked"]
                     else ("⛔ Bloklash", "cb", f"a:u:{target}:blk", "danger")])
    rows.append([("📜 Tarix", "cb", f"a:u:{target}:hist", "primary")])
    return [Reply(text, rows + [back()], edit=edit)]


async def promos(ctx, uid: int, edit: bool = True) -> list:
    rows = await api.call(ctx, uid, "GET", "/api/admin/promos")
    text = "🎁 <b>Promokodlar</b>\n" + "\n".join(
        f"{'🟢' if p['active'] else '⚪'} <code>{p['code']}</code> {p['reward']} achko, {p['used']}/{p['max_uses']}"
        for p in rows[:15])
    buttons = [[(f"{'⏸' if p['active'] else '▶️'} {p['code']}", "cb", f"a:pr:t:{p['id']}", "primary"),
                (f"🗑 {p['code']}", "cb", f"a:pr:d:{p['id']}", "danger")] for p in rows[:15]]
    buttons.append([("➕ Yangi promokod", "cb", "a:pr:add", "success")])
    return [Reply(text, buttons + [back()], edit=edit)]


async def channels(ctx, uid: int, edit: bool = True) -> list:
    rows = await api.call(ctx, uid, "GET", "/api/admin/channels")
    buttons = [[(f"🗑 {c['title']}", "cb", f"a:ch:d:{c['id']}", "danger")] for c in rows]
    buttons.append([("➕ Kanal qo'shish", "cb", "a:ch:add", "success")])
    text = "📢 <b>Majburiy kanallar</b>\n" + "\n".join(f"{escape(c['title'])} ({escape(c['chat_id'])})" for c in rows)
    return [Reply(text, buttons + [back()], edit=edit)]


async def game_list(ctx, uid: int) -> list:
    rows = (await api.call(ctx, uid, "GET", "/api/admin/games"))["games"]
    buttons = [(f"{'🟢' if g['enabled'] else '🔴'} {g['icon']} {g['title']}", "cb", f"a:gm:{g['slug']}",
                "success" if g["enabled"] else "danger") for g in rows]
    return [Reply("🎮 O'yinni tanlang:", [buttons[i:i + 2] for i in range(0, len(buttons), 2)] + [back()], edit=True)]


async def game_card(ctx, uid: int, slug: str, edit: bool = True) -> list:
    rows = (await api.call(ctx, uid, "GET", "/api/admin/games"))["games"]
    g = next((x for x in rows if x["slug"] == slug), None)
    if not g:
        raise AppError("Topilmadi.", 404)
    text = (f"{g['icon']} <b>{g['title']}</b>\nHar {g['unit_size']} natija = {g['unit_reward']} achko\n"
            f"Kunlik limit: {g['daily_limit']}\nHolat: {'yoqilgan' if g['enabled'] else 'o`chirilgan'}")
    toggle = ("⏸ O'chirish", "cb", f"a:gm:{slug}:t", "danger") if g["enabled"] else (
        "▶️ Yoqish", "cb", f"a:gm:{slug}:t", "success")
    return [Reply(text, [[toggle, ("✏️ Mukofot", "cb", f"a:gm:{slug}:e", "primary")], back("a:gm")], edit=edit)]


async def admins(ctx, uid: int, edit: bool = True) -> list:
    rows = await api.call(ctx, uid, "GET", "/api/admin/admins")
    text = "👮 <b>Adminlar</b>\n" + "\n".join(f"<code>{a['user_id']}</code> — {a['role']}" for a in rows)
    buttons = [[(f"🗑 {a['user_id']}", "cb", f"a:ad:d:{a['user_id']}", "danger")] for a in rows]
    buttons.append([("➕ Admin qo'shish", "cb", "a:ad:add", "success")])
    return [Reply(text, buttons + [back()], edit=edit)]


async def settings_view(ctx, uid: int, edit: bool = True) -> list:
    me = await identity(ctx, uid)
    async with ctx.database.tx() as db:
        lines, buttons = [], []
        for key, (name, perm, _) in SETTINGS.items():
            if api.allowed(me, perm):
                lines.append(f"{name}: <code>{escape(await actions.setting(db, key) or '—')}</code>")
                buttons.append((name, "cb", f"a:set:{key}", "primary"))
    if not buttons:
        raise AppError("Ruxsat yo'q.", 403)
    return [Reply("⚙️ <b>Sozlamalar</b>\n" + "\n".join(lines),
                  [buttons[i:i + 2] for i in range(0, len(buttons), 2)] + [back()], edit=edit)]


# ---------------- tugmalar ----------------
async def callback(ctx, uid: int, data: str) -> list:
    from bot.flow import set_state
    p = data.split(":")[1:]
    section, rest = p[0], p[1:]
    if section != "cast":
        await set_state(ctx, uid, "")
    if section == "home":
        return await home(ctx, uid, edit=True)
    if section == "stats":
        d = await api.call(ctx, uid, "GET", "/api/admin/dashboard")
        t = d["totals"]
        games = "\n".join(f"  {g['label']}: {g['value']}" for g in d["games"])
        return [Reply(f"📊 <b>Statistika</b>\nFoydalanuvchilar: {t['users']} (bugun +{t['today_users']})\n"
                      f"Jami achko: {t['points']}\nO'yinlar: {t['plays']}\nBuyurtmalar: {t['orders']} (yangi {t['pending']})\n"
                      f"Referallar: {t['referrals']}\nTekshiruvdagi to'lovlar: {t['topups']}\nTushum: {t['income']} so'm"
                      f"\n\n{games}", [back()], edit=True)]
    if section == "ord":
        return await orders(ctx, uid, rest[0])
    if section == "pay":
        return await payments(ctx, uid)
    if section == "rc":
        await api.call(ctx, uid, "POST", f"/api/admin/topups/{int(rest[0])}/receipt")
        return []
    if section == "sup":
        return await thread(ctx, uid, int(rest[0])) if rest else await support(ctx, uid)
    if section == "usr":
        return await ask(ctx, uid, "users", "adm:find", "Telegram ID yoki @username yuboring:")
    if section == "u":
        target, action = int(rest[0]), rest[1] if len(rest) > 1 else ""
        if action in ("add", "sub"):
            return await ask(ctx, uid, "balance", f"adm:{action}:{target}", "Necha achko? Son yuboring:")
        if action in ("blk", "unblk"):
            await api.call(ctx, uid, "POST", f"/api/admin/users/{target}/block", {"blocked": action == "blk"})
        if action == "hist":
            d = await api.call(ctx, uid, "GET", f"/api/admin/users/{target}")
            text = "\n".join(f"{t['amount']:+d} — {escape(t['note'])} ({when(t['created_at'])})" for t in d["history"][:20])
            return [Reply(text or "Bo'sh.", [back(f"a:u:{target}")], edit=True)]
        return await user_card(ctx, uid, target, edit=True)
    if section == "cast":
        if rest and rest[0] == "go":
            await need(ctx, uid, "broadcast")
            async with ctx.database.tx() as db:
                row = await db.one("SELECT draft FROM users WHERE id = :i FOR UPDATE", i=uid)
                draft = json.loads(row["draft"]) if row["draft"] else None
                # Eski "Yuborish" tugmasi boshqa qoralamani yubormaydi; ikki marta bosish ham ishlamaydi.
                if not draft or draft.pop("token", "") != rest[-1]:
                    raise AppError("Qoralama topilmadi.")
                await db.all("UPDATE users SET draft = '' WHERE id = :i", i=uid)
            result = await api.call(ctx, uid, "POST", "/api/admin/broadcasts", draft)
            return [Reply(f"✅ Yuborish boshlandi: {result['total']} ta foydalanuvchi.", [back()], edit=True)]
        return await ask(ctx, uid, "broadcast", "adm:cast",
                         "Xabar matnini yuboring (yoki rasm + izoh).\nTugma qo'shish uchun oxirgi qatorga yozing:\n"
                         "<code>Tugma matni | https://havola</code>")
    if section == "pr":
        if rest == ["add"]:
            return await ask(ctx, uid, "promo", "adm:promo",
                             "Yuboring: <code>KOD MUKOFOT LIMIT KUN</code>\nMasalan: <code>YANGI2027 500 100 7</code>\n"
                             "KUN yozilmasa muddatsiz.")
        if rest:
            items = await api.call(ctx, uid, "GET", "/api/admin/promos")
            item = next((x for x in items if x["id"] == int(rest[1])), None)
            if item and rest[0] == "d":
                await api.call(ctx, uid, "DELETE", f"/api/admin/promos/{item['id']}")
            elif item:
                await api.call(ctx, uid, "POST", f"/api/admin/promos/{item['id']}", {
                    "code": item["code"], "reward": item["reward"], "max_uses": item["max_uses"],
                    "expires_at": item["expires_at"].isoformat() if item["expires_at"] else None,
                    "active": not item["active"]})
        return await promos(ctx, uid)
    if section == "ch":
        if rest == ["add"]:
            return await ask(ctx, uid, "channels", "adm:channel",
                             "Avval botni kanalga admin qiling. So'ng yuboring:\n<code>@kanal Kanal nomi</code>")
        if rest:
            await api.call(ctx, uid, "DELETE", f"/api/admin/channels/{int(rest[1])}")
        return await channels(ctx, uid)
    if section == "gm":
        if not rest:
            return await game_list(ctx, uid)
        slug, action = rest[0], rest[1] if len(rest) > 1 else ""
        if action == "e":
            return await ask(ctx, uid, "games", f"adm:game:{slug}",
                             "Yuboring: <code>NATIJA ACHKO KUNLIK_LIMIT</code>\nMasalan: <code>1 2 500</code>")
        if action == "t":
            rows = (await api.call(ctx, uid, "GET", "/api/admin/games"))["games"]
            g = next(x for x in rows if x["slug"] == slug)
            await api.call(ctx, uid, "POST", f"/api/admin/games/{slug}", {**g, "enabled": not g["enabled"]})
        return await game_card(ctx, uid, slug)
    if section == "ad":
        if rest == ["add"]:
            return await ask(ctx, uid, "super", "adm:admin",
                             "Yuboring: <code>ID rol</code>\nRollar: moderator, operator, support")
        if rest:
            await api.call(ctx, uid, "DELETE", f"/api/admin/admins/{int(rest[1])}")
        return await admins(ctx, uid)
    if section == "set":
        if rest and rest[0] in SETTINGS:
            name, perm, prompt = SETTINGS[rest[0]]
            return await ask(ctx, uid, perm, f"adm:set:{rest[0]}", f"{name}\n{prompt}\n(o'chirish uchun: -)")
        return await settings_view(ctx, uid)
    if section == "log":
        rows = await api.call(ctx, uid, "GET", "/api/admin/logs")
        text = "\n".join(f"{when(x['created_at'])} {x['admin_id']} {x['action']} {escape(x['details'][:60])}"
                         for x in rows[:25])
        return [Reply("📜 <b>Jurnal</b>\n" + (text or "Bo'sh."), [back()], edit=True)]
    if section == "bk":
        await api.call(ctx, uid, "POST", "/api/admin/backup")
        return [Reply(alert="✅ Backup yuborildi")]
    return []


# ---------------- matnli javoblar ----------------
def parse_cast(message: str, photo: str) -> dict:
    lines = message.strip().split("\n")
    data = {"body": message.strip(), "photo": photo, "button_text": "", "button_url": ""}
    match = re.fullmatch(r"(.{1,64}?)\s*\|\s*((?:https?|tg)://\S+)", lines[-1].strip()) if len(lines) > 1 else None
    if match:
        data.update(body="\n".join(lines[:-1]).strip(), button_text=match[1], button_url=match[2])
    return data


async def on_text(ctx, uid: int, state: str, message: str, photo: str = "") -> list:
    from bot.flow import set_state
    parts = state.split(":")
    kind, message = parts[1], message.strip()
    if kind == "cast":
        await need(ctx, uid, "broadcast")
        data = parse_cast(message, photo)
        if not data["body"] or len(data["body"]) > (1024 if photo else 4096):
            raise AppError("Matn bo'sh yoki juda uzun.")
        token = secrets.token_hex(4)
        async with ctx.database.tx() as db:
            await db.all("UPDATE users SET draft = :d, state = '' WHERE id = :i",
                         d=json.dumps({**data, "token": token}), i=uid)
        await ctx.telegram.send(uid, data["body"], photo=photo, button_text=data["button_text"],
                                button_url=data["button_url"], html=False)
        return [Reply("👆 Xabar shunday ko'rinadi. Hammaga yuborilsinmi?",
                      [[("✅ Yuborish", "cb", f"a:cast:go:{token}", "success"), ("❌ Bekor qilish", "cb", "cancel", "danger")]])]
    if photo:
        raise AppError("Bu yerda matn yuboring.")
    words = message.split()
    if kind == "find":
        rows = await api.call(ctx, uid, "GET", "/api/admin/users", query={"q": message})
        if not rows:
            raise AppError("Topilmadi. Qaytadan yuboring.")
        await set_state(ctx, uid, "")
        return await user_card(ctx, uid, rows[0]["id"])
    if kind in ("add", "sub"):
        if not message.isdigit() or not 0 < int(message) <= 10**9:
            raise AppError("Musbat son yuboring.")
        await set_state(ctx, uid, "")       # avval holat: takror bosilsa ikki marta qo'shilmaydi
        amount = int(message) * (1 if kind == "add" else -1)
        await api.call(ctx, uid, "POST", f"/api/admin/users/{parts[2]}/balance",
                       {"amount": amount, "note": "Admin", "request_id": secrets.token_hex(8)})
        return await user_card(ctx, uid, int(parts[2]))
    if kind == "promo":
        if len(words) not in (3, 4) or (len(words) == 4 and not (words[3].isdigit() and 0 < int(words[3]) <= 3650)):
            raise AppError("Format: KOD MUKOFOT LIMIT KUN")
        expires = (ctx.settings.now() + timedelta(days=int(words[3]))).isoformat() if len(words) == 4 else None
        await api.call(ctx, uid, "POST", "/api/admin/promos",
                       {"code": words[0], "reward": words[1], "max_uses": words[2], "expires_at": expires})
        await set_state(ctx, uid, "")
        return await promos(ctx, uid, edit=False)
    if kind == "channel":
        chat, _, title = message.partition(" ")
        await api.call(ctx, uid, "POST", "/api/admin/channels", {"chat_id": chat, "title": title or chat.lstrip("@")})
        await set_state(ctx, uid, "")
        return await channels(ctx, uid, edit=False)
    if kind == "game":
        if len(words) != 3:
            raise AppError("3 ta son yuboring: NATIJA ACHKO LIMIT")
        rows = (await api.call(ctx, uid, "GET", "/api/admin/games"))["games"]
        g = next(x for x in rows if x["slug"] == parts[2])
        await api.call(ctx, uid, "POST", f"/api/admin/games/{parts[2]}",
                       {"unit_size": words[0], "unit_reward": words[1], "daily_limit": words[2], "enabled": g["enabled"]})
        await set_state(ctx, uid, "")
        return await game_card(ctx, uid, parts[2], edit=False)
    if kind == "admin":
        if len(words) != 2:
            raise AppError("Format: ID rol")
        await api.call(ctx, uid, "POST", "/api/admin/admins", {"user_id": words[0], "role": words[1].lower()})
        await set_state(ctx, uid, "")
        return await admins(ctx, uid, edit=False)
    if kind == "set" and parts[2] in SETTINGS:
        key, value = parts[2], "" if message == "-" else message
        async with ctx.database.tx() as db:
            current = {k: await actions.setting(db, k) for k in SETTINGS}
        current[key] = value
        if SETTINGS[key][1] == "super":
            await api.call(ctx, uid, "POST", "/api/admin/payment", current)
        else:
            await api.call(ctx, uid, "POST", "/api/admin/settings", current)
        await set_state(ctx, uid, "")
        return await settings_view(ctx, uid, edit=False)
    await set_state(ctx, uid, "")
    return []
