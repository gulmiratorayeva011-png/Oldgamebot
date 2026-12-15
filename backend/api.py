"""API yo'llari. Freymvorkdan mustaqil: backend/app.py ularni FastAPI'ga ulaydi."""
import asyncio
import logging
import re
from dataclasses import dataclass, field

from services import actions, admin, broadcast, games, promo, rewards, shop, users, wallet
from services.i18n import LANGS, THEMES, tr
from services.errors import AppError
from services.security import RateLimiter, verify_init_data

log = logging.getLogger("api")


@dataclass
class Context:
    database: object
    settings: object
    telegram: object          # is_member(), send(), bot_username
    limiter: RateLimiter = field(default_factory=lambda: RateLimiter(120, 60))
    tasks: set = field(default_factory=set)

    def spawn(self, coro) -> None:
        task = asyncio.create_task(coro)
        self.tasks.add(task)
        task.add_done_callback(self.tasks.discard)


ROUTES: list[tuple] = []


def route(method: str, path: str, perm: str | None = None):
    """perm=None - oddiy foydalanuvchi; 'any' - istalgan admin; 'super' - faqat Super Admin."""
    def decorator(func):
        ROUTES.append((method, path, perm, func))
        return func
    return decorator


def as_int(value, label="qiymat") -> int:
    try:
        if isinstance(value, bool):
            raise ValueError
        number = int(value)
    except (ValueError, TypeError) as exc:
        raise AppError(f"Noto'g'ri {label}.") from exc
    if abs(number) >= 2**62:
        raise AppError(f"Noto'g'ri {label}.")
    return number


def find_route(method: str, path: str):
    for m, pattern, perm, func in ROUTES:
        match = re.fullmatch(re.sub(r"\{(\w+)\}", r"(?P<\1>[^/]+)", pattern), path)
        if m == method and match:
            return perm, func, match.groupdict()
    return None


def allowed(me: dict | None, perm: str) -> bool:
    if not me or (perm == "super" and not me["super"]):
        return False
    return perm in ("any", "super") or perm in me["perms"]


async def call(ctx: Context, uid: int, method: str, path: str, body: dict | None = None, query: dict | None = None):
    """Admin amallarini botning o'zidan bajarish: Mini App bilan bir xil yo'llar va ruxsatlar."""
    perm, func, params = find_route(method, path)
    async with ctx.database.tx() as db:
        user = await db.one("SELECT * FROM users WHERE id = :i", i=uid)
        me = await admin.identity(db, ctx.settings, uid)
    if not user or not perm or not allowed(me, perm):
        raise AppError("Ruxsat yo'q.", 403)
    return await func(Request(ctx, user, me, body or {}, query or {}, params))


async def dispatch(ctx: Context, method: str, path: str, headers: dict, body: dict, query: dict):
    """(status, javob) qaytaradi. Har bir so'rov initData bilan tekshiriladi."""
    lang = "uz"
    try:
        found = find_route(method, path)
        if found:
            perm, func, params = found
            auth = headers.get("authorization", "")
            tg = verify_init_data(auth[4:] if auth.startswith("tma ") else "", ctx.settings.bot_token)
            uid = int(tg["id"])
            ctx.limiter.check(str(uid))
            async with ctx.database.tx() as db:
                user, _ = await users.upsert(db, ctx.settings, tg)
                me = await admin.identity(db, ctx.settings, uid) if perm else None
            lang = user["lang"] or "uz"
            if perm:
                if not allowed(me, perm):
                    raise AppError("Ruxsat yo'q.", 403)
            elif user["is_blocked"]:
                raise AppError("Siz bloklangansiz.", 403)
            request = Request(ctx, user, me, body or {}, query or {}, params)
            return 200, await func(request)
        return 404, {"error": "Topilmadi."}
    except AppError as exc:
        return exc.status, {"error": tr(lang, exc.message), **exc.extra}
    except Exception:
        log.exception("API xatosi %s %s", method, path)
        return 500, {"error": tr(lang, "Serverda xatolik. Keyinroq urinib ko'ring.")}


@dataclass
class Request:
    ctx: Context
    user: dict
    admin: dict | None
    body: dict
    query: dict
    params: dict

    @property
    def uid(self) -> int:
        return self.user["id"]

    def tx(self):
        return self.ctx.database.tx()


# ---------------- Mini App ----------------
@route("GET", "/api/me")
async def me(r: Request):
    async with r.tx() as db:
        missing = await users.missing_channels(db, r.ctx.telegram, r.uid)
        if not missing:
            await users.confirm_referral(db, r.uid)
        user = await db.one("SELECT * FROM users WHERE id = :i", i=r.uid)
        identity = await admin.identity(db, r.ctx.settings, r.uid)
        return {
            "user": {k: user[k] for k in ("id", "username", "first_name", "photo_url", "balance", "lang", "theme")},
            "referral_reward": int(await actions.setting(db, "referral_reward", "100")),
            "rank": await users.rank(db, r.uid),
            "referrals": await users.referral_stats(db, r.uid),
            "referral_link": f"https://t.me/{r.ctx.telegram.bot_username}?start=ref_{r.uid}",
            "bot_link": f"https://t.me/{r.ctx.telegram.bot_username}",
            "channels": missing,
            "is_admin": identity is not None,
            "level": await rewards.level(db, r.uid),
        }


@route("GET", "/api/rewards")
async def rewards_view(r: Request):
    async with r.tx() as db:
        return await rewards.status(db, r.ctx.settings, r.uid)


@route("POST", "/api/rewards/bonus")
async def rewards_bonus(r: Request):
    await users.require_subscription(r.ctx.database, r.ctx.telegram, r.uid)
    async with r.tx() as db:
        return await rewards.claim_bonus(db, r.ctx.settings, r.uid)


@route("POST", "/api/rewards/tasks/{key}")
async def rewards_task(r: Request):
    await users.require_subscription(r.ctx.database, r.ctx.telegram, r.uid)
    async with r.tx() as db:
        return await rewards.claim_task(db, r.ctx.settings, r.uid, r.params["key"])


@route("GET", "/api/games")
async def game_list(r: Request):
    async with r.tx() as db:
        return await games.catalog(db, r.ctx.settings, r.uid, chat=False)


@route("GET", "/api/games/{slug}/history")
async def game_history(r: Request):
    async with r.tx() as db:
        return await games.history(db, r.uid, r.params["slug"])


@route("POST", "/api/games/{slug}/start")
async def game_start(r: Request):
    await users.require_subscription(r.ctx.database, r.ctx.telegram, r.uid)
    async with r.tx() as db:
        return await games.start(db, r.ctx.settings, r.uid, r.params["slug"])


@route("POST", "/api/sessions/{sid}/finish")
async def game_finish(r: Request):
    await users.require_subscription(r.ctx.database, r.ctx.telegram, r.uid)
    return await games.finish(r.ctx.database, r.ctx.settings, r.uid, r.params["sid"],
                              r.body.get("ticks"), r.body.get("inputs"))


@route("GET", "/api/top")
async def top(r: Request):
    async with r.tx() as db:
        return {"balance": await users.top_balance(db), "referrals": await users.top_referrals(db)}


@route("GET", "/api/history")
async def my_history(r: Request):
    async with r.tx() as db:
        return await wallet.history(db, r.uid, 50)


@route("GET", "/api/shop")
async def shop_view(r: Request):
    async with r.tx() as db:
        return {**shop.products(), "orders": await shop.mine(db, r.uid)}


@route("POST", "/api/orders")
async def order_create(r: Request):
    order = await actions.create_order(r.ctx, r.uid, r.body.get("kind"), r.body.get("stars"),
                                       r.body.get("username"), r.body.get("request_id"))
    return {"id": order["id"], "status": order["status"]}


@route("POST", "/api/prefs")
async def prefs(r: Request):
    lang, theme = r.body.get("lang"), r.body.get("theme")
    if (lang is not None and lang not in LANGS) or (theme is not None and theme not in THEMES):
        raise AppError("Noto'g'ri so'rov.")
    await actions.set_prefs(r.ctx, r.uid, lang, theme)
    return {"ok": True}


@route("GET", "/api/support")
async def support_view(r: Request):
    async with r.tx() as db:
        return await actions.support_thread(db, r.uid)


@route("POST", "/api/support")
async def support_post(r: Request):
    await actions.support_send(r.ctx, r.uid, r.body.get("body"))
    return {"ok": True}


@route("GET", "/api/topups")
async def topups_view(r: Request):
    async with r.tx() as db:
        return await actions.topup_info(db, r.uid)


@route("POST", "/api/topups")
async def topup_create(r: Request):
    item = await actions.create_topup(r.ctx, r.uid, r.body.get("amount"))
    # Chek botga yuboriladi, shuning uchun yo'riqnoma ham botga keladi.
    await r.ctx.telegram.send(r.uid, await actions.payment_text(r.ctx, r.uid, item))
    return item


@route("POST", "/api/promo")
async def promo_redeem(r: Request):
    await users.require_subscription(r.ctx.database, r.ctx.telegram, r.uid)
    async with r.tx() as db:
        return await promo.redeem(db, r.ctx.settings, r.uid, r.body.get("code"))


# ---------------- Admin ----------------
@route("GET", "/api/admin/me", "any")
async def admin_me(r: Request):
    return {**r.admin, "all_perms": admin.PERMS, "roles": admin.ROLES}


@route("GET", "/api/admin/dashboard", "stats")
async def admin_dashboard(r: Request):
    async with r.tx() as db:
        return await admin.dashboard(db, r.ctx.settings)


@route("GET", "/api/admin/users", "users")
async def admin_users(r: Request):
    async with r.tx() as db:
        return await admin.search_users(db, str(r.query.get("q", "")))


@route("GET", "/api/admin/users/{uid}", "users")
async def admin_user(r: Request):
    uid = as_int(r.params["uid"], "ID")
    async with r.tx() as db:
        user = await db.one("SELECT * FROM users WHERE id = :i", i=uid)
        if not user:
            raise AppError("Foydalanuvchi topilmadi.", 404)
        return {"user": user, "history": await wallet.history(db, uid, 50),
                "referrals": await users.referral_stats(db, uid), "orders": await shop.mine(db, uid)}


@route("POST", "/api/admin/users/{uid}/balance", "balance")
async def admin_balance(r: Request):
    uid = as_int(r.params["uid"], "ID")
    async with r.tx() as db:
        balance = await admin.adjust_balance(db, r.uid, uid, as_int(r.body.get("amount"), "miqdor"),
                                             str(r.body.get("note", ""))[:200], str(r.body.get("request_id", "")))
    return {"balance": balance}


@route("POST", "/api/admin/users/{uid}/block", "block")
async def admin_block(r: Request):
    uid, blocked = as_int(r.params["uid"], "ID"), bool(r.body.get("blocked"))
    if uid == r.ctx.settings.super_admin_id:
        raise AppError("Super Adminni bloklab bo'lmaydi.")
    async with r.tx() as db:
        await db.all("UPDATE users SET is_blocked = :b WHERE id = :i", b=blocked, i=uid)
        await admin.log_action(db, r.uid, "block" if blocked else "unblock", str(uid))
    return {"ok": True}


@route("GET", "/api/admin/orders", "orders")
async def admin_orders(r: Request):
    status = str(r.query.get("status", "pending"))
    async with r.tx() as db:
        return await db.all("SELECT * FROM orders WHERE status = :s ORDER BY id DESC LIMIT 100", s=status)


@route("POST", "/api/admin/orders/{oid}", "orders")
async def admin_order(r: Request):
    return await actions.set_order_status(r.ctx, r.uid, as_int(r.params["oid"], "buyurtma"), str(r.body.get("status")))


@route("GET", "/api/admin/topups", "topup")
async def admin_topups(r: Request):
    async with r.tx() as db:
        return await db.all("SELECT t.id, t.user_id, t.amount, t.price, t.status, t.created_at, u.first_name "
                            "FROM topups t JOIN users u ON u.id = t.user_id WHERE t.status = :s "
                            "ORDER BY t.id DESC LIMIT 100", s=str(r.query.get("status", "review")))


@route("POST", "/api/admin/topups/{tid}", "topup")
async def admin_topup(r: Request):
    await actions.decide_topup(r.ctx, r.uid, as_int(r.params["tid"], "to'lov"), r.body.get("approve") is True)
    return {"ok": True}


@route("POST", "/api/admin/topups/{tid}/receipt", "topup")
async def admin_topup_receipt(r: Request):
    await actions.send_receipt(r.ctx, r.uid, as_int(r.params["tid"], "to'lov"))
    return {"ok": True}


@route("GET", "/api/admin/support", "support")
async def admin_support(r: Request):
    async with r.tx() as db:
        return await db.all(
            "SELECT m.user_id, u.first_name, u.username, m.body, m.from_admin, m.created_at FROM support_messages m "
            "JOIN users u ON u.id = m.user_id WHERE m.id IN (SELECT MAX(id) FROM support_messages GROUP BY user_id) "
            "ORDER BY m.from_admin, m.id DESC LIMIT 100")


@route("GET", "/api/admin/support/{uid}", "support")
async def admin_support_thread(r: Request):
    async with r.tx() as db:
        return await actions.support_thread(db, as_int(r.params["uid"], "ID"))


@route("POST", "/api/admin/support/{uid}", "support")
async def admin_support_reply(r: Request):
    await actions.support_reply(r.ctx, r.uid, as_int(r.params["uid"], "ID"), r.body.get("body"))
    return {"ok": True}


@route("GET", "/api/admin/payment", "super")
async def admin_payment(r: Request):
    async with r.tx() as db:
        return {k: await actions.setting(db, k) for k in ("card_number", "card_holder", "topup_packs", "order_chat")}


@route("POST", "/api/admin/payment", "super")
async def admin_payment_save(r: Request):
    card = str(r.body.get("card_number", "")).replace(" ", "")
    holder = str(r.body.get("card_holder", "")).strip()[:64]
    packs = str(r.body.get("topup_packs", "")).strip()
    chat = str(r.body.get("order_chat", "")).strip()
    if card and not re.fullmatch(r"\d{16}", card):
        raise AppError("Karta raqami 16 ta raqam bo'lsin.")
    actions.parse_packs(packs)
    if chat and not re.fullmatch(r"@[A-Za-z0-9_]{4,32}|-100\d{5,20}", chat):
        raise AppError("Buyurtma kanali: @username yoki -100... ID.")
    if chat and not await r.ctx.telegram.is_bot_admin(chat):
        raise AppError("Avval botni buyurtma kanaliga administrator qiling.")
    async with r.tx() as db:
        for key, value in (("card_number", card), ("card_holder", holder), ("topup_packs", packs), ("order_chat", chat)):
            await db.all("INSERT INTO settings (key, value) VALUES (:k, :v) "
                         "ON CONFLICT (key) DO UPDATE SET value = EXCLUDED.value", k=key, v=value)
        await admin.log_action(db, r.uid, "payment", "to'lov sozlamalari o'zgartirildi")
    return {"ok": True}


@route("GET", "/api/admin/promos", "promo")
async def admin_promos(r: Request):
    async with r.tx() as db:
        return await promo.listing(db)


async def _announce(r: Request, item: dict) -> bool:
    async with r.tx() as db:
        row = await db.one("SELECT value FROM settings WHERE key = 'announce_chat'")
    chat = row["value"] if row else ""
    if not chat:
        raise AppError("Promokod saqlandi, lekin e'lon kanali sozlanmagan (Sozlamalar bo'limi).")
    text = (f"🎁 Yangi promokod: {item['code']}\nMukofot: {item['reward']} achko\n"
            f"Limit: {item['max_uses']} ta\n@{r.ctx.telegram.bot_username}")
    return await r.ctx.telegram.send(chat, text, html=False)


@route("POST", "/api/admin/promos", "promo")
async def admin_promo_create(r: Request):
    async with r.tx() as db:
        item = await promo.save(db, r.body)
        await admin.log_action(db, r.uid, "promo_create", item["code"])
    announced = await _announce(r, item) if r.body.get("announce") else None
    return {"id": item["id"], "announced": announced}


@route("POST", "/api/admin/promos/{pid}", "promo")
async def admin_promo_edit(r: Request):
    pid = as_int(r.params["pid"])
    async with r.tx() as db:
        item = await promo.save(db, r.body, pid)
        await admin.log_action(db, r.uid, "promo_edit", item["code"])
    announced = await _announce(r, item) if r.body.get("announce") else None
    return {"id": pid, "announced": announced}


@route("DELETE", "/api/admin/promos/{pid}", "promo")
async def admin_promo_delete(r: Request):
    pid = as_int(r.params["pid"])
    async with r.tx() as db:
        await promo.delete(db, pid)
        await admin.log_action(db, r.uid, "promo_delete", str(pid))
    return {"ok": True}


@route("GET", "/api/admin/channels", "channels")
async def admin_channels(r: Request):
    async with r.tx() as db:
        return await db.all("SELECT * FROM channels ORDER BY id")


@route("POST", "/api/admin/channels", "channels")
async def admin_channel_add(r: Request):
    chat = str(r.body.get("chat_id", "")).strip()
    title, url = str(r.body.get("title", "")).strip()[:128], str(r.body.get("url", "")).strip()
    if not re.fullmatch(r"@[A-Za-z0-9_]{4,32}|-100\d{5,20}", chat):
        raise AppError("Kanal: @username yoki -100... ID ko'rinishida.")
    if chat.startswith("@") and not url:
        url = "https://t.me/" + chat[1:]
    if not title or not url.startswith("https://t.me/"):
        raise AppError("Nom va https://t.me/ havolasini kiriting.")
    if not await r.ctx.telegram.is_bot_admin(chat):
        raise AppError("Avval botni shu kanalga administrator qilib qo'shing.")
    async with r.tx() as db:
        await db.all("INSERT INTO channels (chat_id, title, url) VALUES (:c, :t, :u) "
                     "ON CONFLICT (chat_id) DO UPDATE SET title = EXCLUDED.title, url = EXCLUDED.url",
                     c=chat, t=title, u=url)
        await admin.log_action(db, r.uid, "channel_add", chat)
    return {"ok": True}


@route("DELETE", "/api/admin/channels/{cid}", "channels")
async def admin_channel_delete(r: Request):
    cid = as_int(r.params["cid"])
    async with r.tx() as db:
        await db.all("DELETE FROM channels WHERE id = :i", i=cid)
        await admin.log_action(db, r.uid, "channel_delete", str(cid))
    return {"ok": True}


@route("GET", "/api/admin/games", "games")
async def admin_games(r: Request):
    async with r.tx() as db:
        return {"games": await db.all("SELECT * FROM games ORDER BY position"),
                "settings": {x["key"]: x["value"] for x in await db.all("SELECT key, value FROM settings")}}


@route("POST", "/api/admin/games/{slug}", "games")
async def admin_game_save(r: Request):
    values = {k: as_int(r.body.get(k), k) for k in ("unit_size", "unit_reward", "daily_limit")}
    if not (1 <= values["unit_size"] <= 100000 and 0 <= values["unit_reward"] <= 100000
            and 0 <= values["daily_limit"] <= 10_000_000):
        raise AppError("Qiymatlar chegaradan tashqarida.")
    async with r.tx() as db:
        await db.all("UPDATE games SET unit_size = :unit_size, unit_reward = :unit_reward, "
                     "daily_limit = :daily_limit, enabled = :enabled WHERE slug = :slug",
                     enabled=bool(r.body.get("enabled")), slug=r.params["slug"], **values)
        await admin.log_action(db, r.uid, "game_save", f"{r.params['slug']} {values}")
    return {"ok": True}


@route("POST", "/api/admin/settings", "games")
async def admin_settings(r: Request):
    reward = as_int(r.body.get("referral_reward"), "referal mukofoti")
    extra = []
    for key, count in (("daily_bonus", None), ("task_rewards", len(rewards.TASKS))):
        if r.body.get(key):
            value = str(r.body[key]).replace(" ", "")
            rewards.parse_amounts(value, count)
            extra.append((key, value))
    chat = str(r.body.get("announce_chat", "")).strip()
    if not 0 <= reward <= 1_000_000:
        raise AppError("Referal mukofoti noto'g'ri.")
    if chat and not re.fullmatch(r"@[A-Za-z0-9_]{4,32}|-100\d{5,20}", chat):
        raise AppError("E'lon kanali: @username yoki -100... ID.")
    async with r.tx() as db:
        for key, value in (("referral_reward", str(reward)), ("announce_chat", chat), *extra):
            await db.all("INSERT INTO settings (key, value) VALUES (:k, :v) "
                         "ON CONFLICT (key) DO UPDATE SET value = EXCLUDED.value", k=key, v=value)
        await admin.log_action(db, r.uid, "settings", f"{reward} {chat}")
    return {"ok": True}


@route("GET", "/api/admin/broadcasts", "broadcast")
async def admin_broadcasts(r: Request):
    async with r.tx() as db:
        return await db.all("SELECT * FROM broadcasts ORDER BY id DESC LIMIT 30")


@route("POST", "/api/admin/broadcasts", "broadcast")
async def admin_broadcast(r: Request):
    async with r.tx() as db:
        running = await db.one("SELECT id FROM broadcasts WHERE status = 'sending'")
        if running:
            raise AppError("Oldingi xabar hali yuborilmoqda.")
        item = await broadcast.create(db, r.uid, r.body)
        await admin.log_action(db, r.uid, "broadcast", item["body"][:100])
    r.ctx.spawn(broadcast.run(r.ctx.database, r.ctx.telegram, item["id"]))
    return {"id": item["id"], "total": item["total"]}


@route("GET", "/api/admin/admins", "super")
async def admin_list(r: Request):
    async with r.tx() as db:
        return await db.all("SELECT user_id, role, perms, created_at FROM admins ORDER BY created_at")


@route("POST", "/api/admin/admins", "super")
async def admin_save(r: Request):
    perms = r.body.get("perms")
    async with r.tx() as db:
        await admin.save_admin(db, r.ctx.settings, r.uid, as_int(r.body.get("user_id"), "ID"),
                               str(r.body.get("role")), perms if isinstance(perms, list) else None)
    return {"ok": True}


@route("DELETE", "/api/admin/admins/{uid}", "super")
async def admin_remove(r: Request):
    uid = as_int(r.params["uid"], "ID")
    async with r.tx() as db:
        await db.all("DELETE FROM admins WHERE user_id = :u", u=uid)
        await admin.log_action(db, r.uid, "admin_delete", str(uid))
    return {"ok": True}


@route("GET", "/api/admin/logs", "logs")
async def admin_logs(r: Request):
    async with r.tx() as db:
        return await db.all("SELECT * FROM admin_logs ORDER BY id DESC LIMIT 200")


@route("POST", "/api/admin/backup", "super")
async def admin_backup(r: Request):
    from services import backup
    blob = await backup.dump(r.ctx.database)
    name = f"backup-{r.ctx.settings.today()}.json.gz"
    if not await r.ctx.telegram.send_file(r.uid, name, blob):
        raise AppError("Faylni yuborib bo'lmadi. Avval botga /start yuboring.")
    async with r.tx() as db:
        await admin.log_action(db, r.uid, "backup", name)
    return {"ok": True}
