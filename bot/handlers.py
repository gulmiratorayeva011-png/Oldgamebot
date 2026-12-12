"""Bot komandalari (barcha matnlar o'zbek tilida)."""
from html import escape

from aiogram import F, Router
from aiogram.filters import Command, CommandObject, CommandStart
from aiogram.types import CallbackQuery, InlineKeyboardButton, Message, WebAppInfo

from bot import keyboards
from services import admin, games, users

router = Router()
router.message.filter(F.chat.type == "private")

HELP = ("ℹ️ <b>Buyruqlar</b>\n/start — boshlash\n/profile — profil\n/balance — balans\n/games — o'yinlar\n"
        "/top — reyting\n/referral — do'stlarni taklif qilish\n/shop — do'kon\n/help — yordam\n\n"
        "O'yin o'ynang, achko yig'ing va Stars yoki Premium buyurtma qiling.\n1 Stars = 5000 achko.")


def tg_dict(user) -> dict:
    return {"id": user.id, "username": user.username, "first_name": user.first_name}


def parse_referrer(args: str | None) -> int | None:
    if args and args.startswith("ref_") and args[4:].isdigit() and len(args) < 23:
        return int(args[4:])
    return None


async def ensure(message: Message, database, settings, telegram, referrer=None) -> dict | None:
    """Ro'yxatdan o'tkazadi; bloklangan yoki obuna bo'lmagan bo'lsa None qaytaradi."""
    async with database.tx() as db:
        user, _ = await users.upsert(db, settings, tg_dict(message.from_user), referrer)
        missing = await users.missing_channels(db, telegram, user["id"])
        inviter = None if missing or user["is_blocked"] else await users.confirm_referral(db, user["id"])
    if user["is_blocked"]:
        await message.answer("⛔ Siz bloklangansiz.")
        return None
    if inviter:
        await telegram.send(inviter, "🎉 Yangi referal uchun achko qo'shildi!")
    if missing:
        await message.answer("Davom etish uchun kanallarga obuna bo'ling:", reply_markup=keyboards.subscribe(missing))
        return None
    return user


@router.message(CommandStart())
async def start(message: Message, command: CommandObject, database, settings, telegram):
    user = await ensure(message, database, settings, telegram, parse_referrer(command.args))
    if user:
        await message.answer(
            f"👋 Salom, <b>{escape(message.from_user.first_name)}</b>!\n"
            f"O'ynang va achko yig'ing.\n💰 Balans: <b>{user['balance']}</b> achko",
            reply_markup=keyboards.markup(keyboards.app_button(settings, "🎮 Ilovani ochish")))


@router.message(Command("profile"))
async def profile(message: Message, database, settings, telegram):
    user = await ensure(message, database, settings, telegram)
    if not user:
        return
    async with database.tx() as db:
        place, refs = await users.rank(db, user["id"]), await users.referral_stats(db, user["id"])
    await message.answer(
        f"👤 <b>{escape(user['first_name'])}</b>\n🆔 <code>{user['id']}</code>\n💰 {user['balance']} achko\n"
        f"🏆 O'rin: {place}\n👥 Referallar: {refs['active']}",
        reply_markup=keyboards.markup(keyboards.app_button(settings, "👤 Profil", "profile")))


@router.message(Command("balance"))
async def balance(message: Message, database, settings, telegram):
    user = await ensure(message, database, settings, telegram)
    if user:
        await message.answer(f"💰 Balansingiz: <b>{user['balance']}</b> achko")


@router.message(Command("games"))
async def game_list(message: Message, database, settings, telegram):
    user = await ensure(message, database, settings, telegram)
    if not user:
        return
    async with database.tx() as db:
        items = await games.catalog(db, settings, user["id"])
    lines = [f"{g['icon']} {g['title']}: bugun {g['today']}/{g['daily_limit']}, rekord {g['best']}" for g in items]
    await message.answer("🎮 <b>O'yinlar</b>\n" + "\n".join(lines),
                         reply_markup=keyboards.markup(keyboards.app_button(settings, "▶️ O'ynash", "games")))


@router.message(Command("top"))
async def top(message: Message, database, settings, telegram):
    if not await ensure(message, database, settings, telegram):
        return
    async with database.tx() as db:
        rows = await users.top_balance(db, 10)
    lines = [f"{i}. {escape(r['first_name'])} — {r['result']}" for i, r in enumerate(rows, 1)]
    await message.answer("🏆 <b>TOP 10</b>\n" + "\n".join(lines),
                         reply_markup=keyboards.markup(keyboards.app_button(settings, "To'liq reyting", "top")))


@router.message(Command("referral"))
async def referral(message: Message, database, settings, telegram):
    user = await ensure(message, database, settings, telegram)
    if not user:
        return
    async with database.tx() as db:
        stats = await users.referral_stats(db, user["id"])
        row = await db.one("SELECT value FROM settings WHERE key = 'referral_reward'")
    await message.answer(
        f"👥 Har bir yangi do'st uchun <b>{row['value']}</b> achko.\n\nHavolangiz:\n"
        f"https://t.me/{telegram.bot_username}?start=ref_{user['id']}\n\n"
        f"Taklif qilingan: {stats['total']}\nTasdiqlangan: {stats['active']}\nIshlangan: {stats['earned']} achko")


@router.message(Command("shop"))
async def shop(message: Message, database, settings, telegram):
    if await ensure(message, database, settings, telegram):
        await message.answer("🛍 Stars va Premium do'koni",
                             reply_markup=keyboards.markup(keyboards.app_button(settings, "Do'konni ochish", "shop")))


@router.message(Command("help"))
async def help_(message: Message):
    await message.answer(HELP)


@router.message(Command("admin"))
async def admin_panel(message: Message, database, settings):
    async with database.tx() as db:
        identity = await admin.identity(db, settings, message.from_user.id)
    if not identity:
        await message.answer("Ruxsat yo'q.")
        return
    button = InlineKeyboardButton(text="⚙️ Admin panel", web_app=WebAppInfo(url=f"{settings.webapp_url}/admin/"))
    await message.answer(f"Rolingiz: {identity['role']}", reply_markup=keyboards.markup([button]))


@router.message(F.photo)
async def photo_id(message: Message, database, settings):
    """Admin rasm yuborsa, ommaviy xabar uchun file_id qaytaradi."""
    async with database.tx() as db:
        identity = await admin.identity(db, settings, message.from_user.id)
    if identity and "broadcast" in identity["perms"]:
        await message.answer(f"Rasm ID (admin panelga nusxalang):\n<code>{message.photo[-1].file_id}</code>")


@router.callback_query(F.data == "check_sub")
async def check_subscription(call: CallbackQuery, database, settings, telegram):
    uid = call.from_user.id
    async with database.tx() as db:
        user, _ = await users.upsert(db, settings, tg_dict(call.from_user))
        missing = await users.missing_channels(db, telegram, uid)
        inviter = None if missing or user["is_blocked"] else await users.confirm_referral(db, uid)
    if missing:
        await call.answer("Hali barcha kanallarga obuna bo'lmadingiz.", show_alert=True)
        return
    if inviter:
        await telegram.send(inviter, "🎉 Yangi referal uchun achko qo'shildi!")
    await call.answer("Rahmat!")
    await telegram.bot.send_message(uid, "✅ Obuna tasdiqlandi.", reply_markup=keyboards.markup(
        keyboards.app_button(settings, "🎮 Ilovani ochish")))
