"""Bot va Mini App uchun umumiy amallar (xabarlar bilan)."""
from html import escape

from services import admin, shop, wallet
from services.errors import AppError
from services.i18n import LANGS, THEMES, tr


async def lang_of(db, user_id: int) -> str:
    row = await db.one("SELECT lang FROM users WHERE id = :i", i=user_id)
    return (row and row["lang"]) or "uz"


async def setting(db, key: str, default: str = "") -> str:
    row = await db.one("SELECT value FROM settings WHERE key = :k", k=key)
    return row["value"] if row else default


async def set_prefs(ctx, user_id: int, lang: str | None = None, theme: str | None = None) -> None:
    async with ctx.database.tx() as db:
        if lang in LANGS:
            await db.all("UPDATE users SET lang = :v WHERE id = :i", v=lang, i=user_id)
        if theme in THEMES:
            await db.all("UPDATE users SET theme = :v WHERE id = :i", v=theme, i=user_id)
    if lang in LANGS:
        await ctx.telegram.localize(user_id, lang)


async def staff(db, settings, perm: str) -> list[int]:
    ids = [settings.super_admin_id]
    for row in await db.all("SELECT user_id, perms FROM admins"):
        if perm in row["perms"].split(",") and row["user_id"] not in ids:
            ids.append(row["user_id"])
    return ids


async def require_perm(ctx, user_id: int, perm: str) -> None:
    async with ctx.database.tx() as db:
        me = await admin.identity(db, ctx.settings, user_id)
    if not me or perm not in me["perms"]:
        raise AppError("Ruxsat yo'q.", 403)


# ---------------- buyurtma ----------------
async def create_order(ctx, user_id: int, kind, stars, username, request_id) -> dict:
    async with ctx.database.tx() as db:
        order = await shop.create(db, user_id, kind, stars, username, request_id)
        team = await staff(db, ctx.settings, "orders")
    for admin_id in team:
        await ctx.telegram.send(admin_id, order_card(order), buttons=order_buttons(order), html=False)
    return order


def order_card(order: dict) -> str:
    return (f"🛒 Buyurtma #{order['id']}\n🎁 {shop.title(order)}\n👤 @{order['target_username']}\n"
            f"🆔 {order['user_id']}\n💰 {order['price']} achko\n📌 Holat: {shop.STATUSES[order['status']]}")


def order_buttons(order: dict) -> list | None:
    """Admin botning o'zida bosadigan tugmalar."""
    allowed = shop.TRANSITIONS.get(order["status"], set())
    if not allowed:
        return None
    oid = order["id"]
    row = [("✅ Bajarildi", "cb", f"ord:ask:done:{oid}", "success")]
    if "processing" in allowed:
        row.append(("⏳ Kutilmoqda", "cb", f"ord:processing:{oid}", "primary"))
    return [row, [("❌ Rad etildi", "cb", f"ord:ask:cancelled:{oid}", "danger")]]


def mask(username: str) -> str:
    return username[:3] + "***"


async def set_order_status(ctx, admin_id: int, order_id: int, status: str) -> dict:
    async with ctx.database.tx() as db:
        order = await shop.set_status(db, order_id, status, admin_id)
        await admin.log_action(db, admin_id, "order", f"#{order_id} {status}")
        lang = await lang_of(db, order["user_id"])
        channel = await setting(db, "order_chat")
    text = tr(lang, "Buyurtma #{id} ({product}, @{username}): {status}.", id=order_id,
              product=tr(lang, shop.title(order)), username=order["target_username"],
              status=tr(lang, shop.STATUSES[status]))
    if status == "cancelled":
        text += "\n" + tr(lang, "{price} achko hisobingizga qaytarildi.", price=order["price"])
    await ctx.telegram.send(order["user_id"], text, html=False, effect="party" if status == "done" else None)
    posted = None
    if status == "done" and channel:
        # Kanalda username qisman yashiriladi.
        posted = await ctx.telegram.send(
            channel, f"✅ Buyurtma #{order_id} bajarildi\n🎁 {shop.title(order)}\n"
                     f"👤 @{mask(order['target_username'])}\n💰 {order['price']:,} achko\n\n"
                     f"🤖 @{ctx.telegram.bot_username}".replace(",", " "), html=False)
    return {"ok": True, "channel": posted}


# ---------------- achko sotib olish ----------------
def parse_packs(value: str) -> list[dict]:
    packs = []
    for part in value.split(","):
        try:
            amount, price = (int(x) for x in part.strip().split(":"))
        except ValueError as exc:
            raise AppError("Paketlar 25000:1000,50000:2000 ko'rinishida bo'lsin.") from exc
        if not (0 < amount <= 10**9 and 0 < price <= 10**9):
            raise AppError("Paket qiymatlari noto'g'ri.")
        packs.append({"amount": amount, "price": price})
    if not 1 <= len(packs) <= 20:
        raise AppError("1 tadan 20 tagacha paket bo'lsin.")
    return packs


async def topup_info(db, user_id: int) -> dict:
    return {
        "packs": parse_packs(await setting(db, "topup_packs")),
        "card": await setting(db, "card_number"),
        "holder": await setting(db, "card_holder"),
        "items": await db.all("SELECT id, amount, price, status, created_at FROM topups "
                              "WHERE user_id = :u AND status <> 'cancelled' ORDER BY id DESC LIMIT 20", u=user_id),
    }


async def create_topup(ctx, user_id: int, amount) -> dict:
    async with ctx.database.tx() as db:
        await wallet.lock_user(db, user_id)
        info = await topup_info(db, user_id)
        if not info["card"]:
            raise AppError("To'lov hozircha sozlanmagan. Support'ga yozing.")
        pack = next((p for p in info["packs"] if type(amount) is int and p["amount"] == amount), None)
        if not pack:
            raise AppError("Bunday paket yo'q.")
        await db.all("UPDATE topups SET status = 'cancelled' WHERE user_id = :u AND status = 'waiting'", u=user_id)
        row = await db.one("INSERT INTO topups (user_id, amount, price) VALUES (:u, :a, :p) RETURNING id",
                           u=user_id, a=pack["amount"], p=pack["price"])
    return {"id": row["id"], **pack, "card": info["card"], "holder": info["holder"]}


async def payment_text(ctx, user_id: int, item: dict) -> str:
    async with ctx.database.tx() as db:
        lang = await lang_of(db, user_id)
    return tr(lang, "💳 To'lov #{id}\n\n<b>{price} so'm</b> ni quyidagi kartaga o'tkazing:\n<code>{card}</code>\n"
                    "{holder}\n\nSo'ng <b>chek skrinshotini</b> shu botga rasm qilib yuboring. Admin tasdiqlagach "
                    "{amount} achko qo'shiladi.", id=item["id"], price=item["price"], card=escape(item["card"]),
              holder=escape(item["holder"]), amount=item["amount"])


def _review_buttons(topup_id: int) -> list:
    return [[("✅ Tasdiqlash", "cb", f"tp:ok:{topup_id}"), ("❌ Rad etish", "cb", f"tp:no:{topup_id}")]]


def _review_caption(item: dict) -> str:
    return (f"💳 To'lov #{item['id']}\nFoydalanuvchi: {item['user_id']}\n{item['price']} so'm → {item['amount']} achko\n"
            "Tasdiqlashdan oldin pul kartaga tushganini tekshiring!")


async def submit_receipt(ctx, user_id: int, file_id: str, unique_id: str) -> None:
    async with ctx.database.tx() as db:
        await wallet.lock_user(db, user_id)
        item = await db.one("SELECT * FROM topups WHERE user_id = :u AND status = 'waiting' ORDER BY id DESC LIMIT 1",
                            u=user_id)
        if not item:
            raise AppError("Kutilayotgan to'lov topilmadi. Avval paket tanlang.")
        if await db.one("SELECT id FROM topups WHERE receipt_uid = :r AND status IN ('review', 'approved')", r=unique_id):
            raise AppError("Bu chek avval yuborilgan.")
        count = await db.one("SELECT COUNT(*) AS c FROM topups WHERE user_id = :u AND status = 'review'", u=user_id)
        if count["c"] >= 3:
            raise AppError("Tekshirilayotgan to'lovlaringiz ko'p. Javobni kuting.")
        await db.all("UPDATE topups SET status = 'review', receipt_id = :f, receipt_uid = :r, updated_at = now() "
                     "WHERE id = :i", f=file_id, r=unique_id, i=item["id"])
        team = await staff(db, ctx.settings, "topup")
    for admin_id in team:
        await ctx.telegram.send(admin_id, _review_caption(item), photo=file_id,
                                buttons=_review_buttons(item["id"]), html=False)


async def send_receipt(ctx, admin_id: int, topup_id: int) -> None:
    async with ctx.database.tx() as db:
        item = await db.one("SELECT * FROM topups WHERE id = :i", i=topup_id)
    if not item or not item["receipt_id"]:
        raise AppError("Chek topilmadi.", 404)
    buttons = _review_buttons(topup_id) if item["status"] == "review" else None
    if not await ctx.telegram.send(admin_id, _review_caption(item), photo=item["receipt_id"], buttons=buttons, html=False):
        raise AppError("Chekni yuborib bo'lmadi. Avval botga /start yuboring.")


async def decide_topup(ctx, admin_id: int, topup_id: int, approve: bool) -> None:
    async with ctx.database.tx() as db:
        item = await db.one("SELECT * FROM topups WHERE id = :i FOR UPDATE", i=topup_id)
        if not item:
            raise AppError("To'lov topilmadi.", 404)
        if item["status"] != "review":
            raise AppError("Bu to'lov bo'yicha qaror qabul qilingan.", 409)
        await db.all("UPDATE topups SET status = :s, admin_id = :a, updated_at = now() WHERE id = :i",
                     s="approved" if approve else "rejected", a=admin_id, i=topup_id)
        if approve:
            await wallet.change_balance(db, item["user_id"], item["amount"], "topup", f"topup:{topup_id}",
                                        "Achko xaridi", admin_id)
        await admin.log_action(db, admin_id, "topup", f"#{topup_id} {'approved' if approve else 'rejected'}")
        lang = await lang_of(db, item["user_id"])
    message = ("✅ To'lov #{id} tasdiqlandi: +{amount} achko." if approve
               else "❌ To'lov #{id} rad etildi. Savol bo'lsa Support'ga yozing.")
    await ctx.telegram.send(item["user_id"], tr(lang, message, id=topup_id, amount=item["amount"]), html=False,
                            effect="party" if approve else None)


# ---------------- support ----------------
async def support_thread(db, user_id: int) -> list[dict]:
    rows = await db.all("SELECT from_admin, body, created_at FROM support_messages WHERE user_id = :u "
                        "ORDER BY id DESC LIMIT 50", u=user_id)
    return rows[::-1]


async def support_send(ctx, user_id: int, body) -> None:
    body = str(body or "").strip()
    if not body or len(body) > 2000:
        raise AppError("Xabar bo'sh yoki juda uzun.")
    async with ctx.database.tx() as db:
        user = await wallet.lock_user(db, user_id)
        recent = await db.all("SELECT from_admin FROM support_messages WHERE user_id = :u ORDER BY id DESC LIMIT 5",
                              u=user_id)
        if len(recent) == 5 and not any(r["from_admin"] for r in recent):
            raise AppError("Javobni kuting, keyin yana yozing.", 429)
        await db.all("INSERT INTO support_messages (user_id, body) VALUES (:u, :b)", u=user_id, b=body)
        team = await staff(db, ctx.settings, "support")
    for admin_id in team:
        await ctx.telegram.send(admin_id, f"🆘 Support: {user['first_name']} ({user_id})\n\n{body}",
                                buttons=[[("✍️ Javob yozish", "cb", f"sup:{user_id}")]], html=False)


async def support_reply(ctx, admin_id: int, user_id: int, body) -> None:
    body = str(body or "").strip()
    if not body or len(body) > 2000:
        raise AppError("Xabar bo'sh yoki juda uzun.")
    async with ctx.database.tx() as db:
        await wallet.lock_user(db, user_id)
        await db.all("INSERT INTO support_messages (user_id, from_admin, admin_id, body) VALUES (:u, TRUE, :a, :b)",
                     u=user_id, a=admin_id, b=body)
        await admin.log_action(db, admin_id, "support", f"{user_id}: {body[:80]}")
        lang = await lang_of(db, user_id)
    await ctx.telegram.send(user_id, tr(lang, "🆘 Support javobi:\n{body}", body=body), html=False)
