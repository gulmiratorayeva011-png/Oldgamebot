"""Tarjimalar. Kalit - o'zbekcha matn, qiymat - (ruscha, inglizcha)."""
LANGS = {"uz": "🇺🇿 O'zbekcha", "ru": "🇷🇺 Русский", "en": "🇬🇧 English"}
THEMES = {"emerald": "💚 Zumrad", "ocean": "🌊 Okean", "violet": "🔮 Binafsha",
          "sunset": "🌅 Shafaq", "rose": "🌸 Atirgul", "gold": "👑 Oltin"}

T = {
    # menyu
    "🎮 O'yinlar": ("🎮 Игры", "🎮 Games"),
    "👤 Profil": ("👤 Профиль", "👤 Profile"),
    "🛍 Do'kon": ("🛍 Магазин", "🛍 Shop"),
    "💳 Achko sotib olish": ("💳 Купить очки", "💳 Buy points"),
    "🏆 Reyting": ("🏆 Рейтинг", "🏆 Leaderboard"),
    "👥 Referal": ("👥 Рефералы", "👥 Referrals"),
    "🎁 Promokod": ("🎁 Промокод", "🎁 Promo code"),
    "🆘 Support": ("🆘 Поддержка", "🆘 Support"),
    "📖 Qo'llanma": ("📖 Инструкция", "📖 Guide"),
    "⚙️ Til va rang": ("⚙️ Язык и цвет", "⚙️ Language & colour"),
    "📱 Ilovani ochish": ("📱 Открыть приложение", "📱 Open app"),
    "O'ynash": ("Играть", "Play"),
    # buyruqlar
    "Boshlash": ("Начать", "Start"), "Profil": ("Профиль", "Profile"), "Balans": ("Баланс", "Balance"),
    "O'yinlar": ("Игры", "Games"), "Reyting": ("Рейтинг", "Leaderboard"), "Referal": ("Рефералы", "Referrals"),
    "Do'kon": ("Магазин", "Shop"), "Yordam": ("Помощь", "Help"), "Achko sotib olish": ("Купить очки", "Buy points"),
    "Support": ("Поддержка", "Support"), "Qo'llanma": ("Инструкция", "Guide"), "Til va rang": ("Язык и цвет", "Language & colour"),
    "Promokod": ("Промокод", "Promo code"),
    # umumiy
    "👋 Salom, <b>{name}</b>!\n💰 Balans: <b>{balance}</b> achko\n\nPastdagi menyudan tanlang.":
        ("👋 Привет, <b>{name}</b>!\n💰 Баланс: <b>{balance}</b> очков\n\nВыберите в меню ниже.",
         "👋 Hi, <b>{name}</b>!\n💰 Balance: <b>{balance}</b> points\n\nChoose from the menu below."),
    "⛔ Siz bloklangansiz.": ("⛔ Вы заблокированы.", "⛔ You are blocked."),
    "Davom etish uchun kanallarga obuna bo'ling:": ("Чтобы продолжить, подпишитесь на каналы:", "Subscribe to these channels to continue:"),
    "✅ Obuna bo'ldim": ("✅ Я подписался", "✅ I subscribed"),
    "Hali barcha kanallarga obuna bo'lmadingiz.": ("Вы ещё не подписались на все каналы.", "You have not joined all channels yet."),
    "✅ Obuna tasdiqlandi.": ("✅ Подписка подтверждена.", "✅ Subscription confirmed."),
    "🎉 Yangi referal uchun achko qo'shildi!": ("🎉 Начислены очки за нового реферала!", "🎉 Points added for a new referral!"),
    "✅ Til saqlandi.": ("✅ Язык сохранён.", "✅ Language saved."),
    "Tilni tanlang:": ("Выберите язык:", "Choose a language:"),
    "🎨 Mini App rangini tanlang:": ("🎨 Выберите цвет мини-приложения:", "🎨 Choose the Mini App colour:"),
    "✅ Rang saqlandi.": ("✅ Цвет сохранён.", "✅ Colour saved."),
    "Bekor qilish": ("Отмена", "Cancel"), "Bekor qilindi.": ("Отменено.", "Cancelled."),
    "Menyudan tanlang.": ("Выберите в меню.", "Please choose from the menu."),
    "👤 <b>{name}</b>\n🆔 <code>{id}</code>\n💰 {balance} achko\n🏆 O'rin: {rank}\n👥 Referallar: {refs}":
        ("👤 <b>{name}</b>\n🆔 <code>{id}</code>\n💰 {balance} очков\n🏆 Место: {rank}\n👥 Рефералы: {refs}",
         "👤 <b>{name}</b>\n🆔 <code>{id}</code>\n💰 {balance} points\n🏆 Rank: {rank}\n👥 Referrals: {refs}"),
    "📜 Achkolar tarixi": ("📜 История очков", "📜 Points history"),
    "📦 Buyurtmalarim": ("📦 Мои заказы", "📦 My orders"),
    "Hozircha bo'sh.": ("Пока пусто.", "Nothing yet."),
    "💰 Balansingiz: <b>{balance}</b> achko": ("💰 Ваш баланс: <b>{balance}</b> очков", "💰 Your balance: <b>{balance}</b> points"),
    # o'yinlar
    "🎮 <b>O'yinlar</b>\nBarcha o'yinlar ilovada. 2048 ni shu chatda ham o'ynash mumkin.":
        ("🎮 <b>Игры</b>\nВсе игры в приложении. 2048 можно играть прямо в чате.",
         "🎮 <b>Games</b>\nAll games are in the app. You can also play 2048 right here."),
    "{icon} {title}: bugun {today}/{limit}, rekord {best}": ("{icon} {title}: сегодня {today}/{limit}, рекорд {best}", "{icon} {title}: today {today}/{limit}, best {best}"),
    "🔢 2048 ni chatda o'ynash": ("🔢 Играть в 2048 в чате", "🔢 Play 2048 in chat"),
    "🔢 <b>2048</b>\nNatija: <b>{score}</b>": ("🔢 <b>2048</b>\nСчёт: <b>{score}</b>", "🔢 <b>2048</b>\nScore: <b>{score}</b>"),
    "⏹ Yakunlash": ("⏹ Завершить", "⏹ Finish"),
    "↻ Qayta boshlash": ("↻ Заново", "↻ Restart"),
    "🏁 O'yin tugadi. Natija: <b>{score}</b>\nMukofot: +{reward} achko\nBalans: {balance}":
        ("🏁 Игра окончена. Счёт: <b>{score}</b>\nНаграда: +{reward} очков\nБаланс: {balance}",
         "🏁 Game over. Score: <b>{score}</b>\nReward: +{reward} points\nBalance: {balance}"),
    # reyting, referal
    "🏆 <b>TOP 10</b>": ("🏆 <b>ТОП 10</b>", "🏆 <b>TOP 10</b>"),
    "👥 Referal TOP": ("👥 Топ рефералов", "👥 Referral top"), "💰 Achko TOP": ("💰 Топ очков", "💰 Points top"),
    "👥 <b>Do'stlarni taklif qiling</b>\nHar bir yangi do'st uchun <b>{reward}</b> achko.\n\n🔗 <code>{link}</code>\n\nTaklif qilingan: {total}\nTasdiqlangan: {active}\nIshlangan: {earned} achko":
        ("👥 <b>Приглашайте друзей</b>\nЗа каждого нового друга <b>{reward}</b> очков.\n\n🔗 <code>{link}</code>\n\nПриглашено: {total}\nПодтверждено: {active}\nЗаработано: {earned} очков",
         "👥 <b>Invite friends</b>\n<b>{reward}</b> points for every new friend.\n\n🔗 <code>{link}</code>\n\nInvited: {total}\nConfirmed: {active}\nEarned: {earned} points"),
    "📤 Do'stlarga yuborish": ("📤 Отправить друзьям", "📤 Share with friends"),
    # do'kon
    "🛍 <b>Do'kon</b>\n1 Stars = 5000 achko. Paketni tanlang:": ("🛍 <b>Магазин</b>\n1 Stars = 5000 очков. Выберите пакет:", "🛍 <b>Shop</b>\n1 Stars = 5000 points. Choose a package:"),
    "💎 1 oylik Premium — {price}": ("💎 Premium на 1 месяц — {price}", "💎 1-month Premium — {price}"),
    "{product} kimga? Username yuboring (masalan @foydalanuvchi):": ("Кому {product}? Отправьте username (например @user):", "Who is {product} for? Send the username (e.g. @user):"),
    "✅ Buyurtma #{id} qabul qilindi. Bajarilganda xabar beramiz.": ("✅ Заказ #{id} принят. Сообщим, когда выполним.", "✅ Order #{id} accepted. We will notify you when it is done."),
    "Buyurtma #{id} ({product}, @{username}): {status}.": ("Заказ #{id} ({product}, @{username}): {status}.", "Order #{id} ({product}, @{username}): {status}."),
    "{price} achko hisobingizga qaytarildi.": ("{price} очков возвращено на баланс.", "{price} points were returned to your balance."),
    "Yangi": ("Новый", "New"), "Kutilmoqda": ("Ожидает", "Pending"), "Rad etildi": ("Отклонён", "Rejected"),
    "Bajarildi": ("Выполнен", "Completed"),
    "1 oylik Telegram Premium": ("Telegram Premium на 1 месяц", "1-month Telegram Premium"),
    # achko sotib olish
    "💳 <b>Achko sotib olish</b>\nPaketni tanlang:": ("💳 <b>Купить очки</b>\nВыберите пакет:", "💳 <b>Buy points</b>\nChoose a package:"),
    "{amount} achko — {price} so'm": ("{amount} очков — {price} сум", "{amount} points — {price} UZS"),
    "💳 To'lov #{id}\n\n<b>{price} so'm</b> ni quyidagi kartaga o'tkazing:\n<code>{card}</code>\n{holder}\n\nSo'ng <b>chek skrinshotini</b> shu botga rasm qilib yuboring. Admin tasdiqlagach {amount} achko qo'shiladi.":
        ("💳 Платёж #{id}\n\nПереведите <b>{price} сум</b> на карту:\n<code>{card}</code>\n{holder}\n\nЗатем отправьте <b>скриншот чека</b> фотографией в этот бот. После проверки администратором начислим {amount} очков.",
         "💳 Payment #{id}\n\nTransfer <b>{price} UZS</b> to this card:\n<code>{card}</code>\n{holder}\n\nThen send a <b>screenshot of the receipt</b> to this bot as a photo. {amount} points are added after an admin confirms."),
    "✅ Chek qabul qilindi. Admin tekshirgach xabar beramiz.": ("✅ Чек получен. Сообщим после проверки.", "✅ Receipt received. We will notify you after checking."),
    "✅ To'lov #{id} tasdiqlandi: +{amount} achko.": ("✅ Платёж #{id} подтверждён: +{amount} очков.", "✅ Payment #{id} approved: +{amount} points."),
    "❌ To'lov #{id} rad etildi. Savol bo'lsa Support'ga yozing.": ("❌ Платёж #{id} отклонён. Если есть вопросы, напишите в поддержку.", "❌ Payment #{id} was rejected. Contact Support if you have questions."),
    "Chekni rasm (skrinshot) qilib yuboring.": ("Отправьте чек как фото (скриншот).", "Send the receipt as a photo (screenshot)."),
    # promo, support
    "🎁 Promokodni yuboring:": ("🎁 Отправьте промокод:", "🎁 Send the promo code:"),
    "🎉 +{reward} achko! Balans: {balance}": ("🎉 +{reward} очков! Баланс: {balance}", "🎉 +{reward} points! Balance: {balance}"),
    "🆘 Savolingizni bitta xabar qilib yozing:": ("🆘 Напишите ваш вопрос одним сообщением:", "🆘 Write your question in one message:"),
    "✅ Xabaringiz yuborildi. Javob shu botga keladi.": ("✅ Сообщение отправлено. Ответ придёт в этот бот.", "✅ Message sent. The reply will arrive in this bot."),
    "🆘 Support javobi:\n{body}": ("🆘 Ответ поддержки:\n{body}", "🆘 Support reply:\n{body}"),
    "✍️ Javob yozish": ("✍️ Ответить", "✍️ Reply"),
    # xatolar
    "Avval kanallarga obuna bo'ling.": ("Сначала подпишитесь на каналы.", "Subscribe to the channels first."),
    "Siz bloklangansiz.": ("Вы заблокированы.", "You are blocked."),
    "Ilovani Telegram ichida qaytadan oching.": ("Откройте приложение заново в Telegram.", "Reopen the app inside Telegram."),
    "Juda ko'p so'rov. Biroz kuting.": ("Слишком много запросов. Подождите.", "Too many requests. Please wait."),
    "Serverda xatolik. Keyinroq urinib ko'ring.": ("Ошибка сервера. Попробуйте позже.", "Server error. Please try later."),
    "Achko yetarli emas.": ("Недостаточно очков.", "Not enough points."),
    "Username noto'g'ri. Masalan: @foydalanuvchi": ("Неверный username. Пример: @user", "Invalid username. Example: @user"),
    "Noto'g'ri so'rov.": ("Неверный запрос.", "Invalid request."),
    "Bunday paket yo'q.": ("Такого пакета нет.", "No such package."),
    "Promokod topilmadi.": ("Промокод не найден.", "Promo code not found."),
    "Promokod muddati tugagan.": ("Срок промокода истёк.", "The promo code has expired."),
    "Siz bu promokodni ishlatgansiz.": ("Вы уже использовали этот промокод.", "You already used this promo code."),
    "Promokod limiti tugagan.": ("Лимит промокода исчерпан.", "The promo code limit is used up."),
    "Bu o'yin hozircha o'chirilgan.": ("Эта игра сейчас отключена.", "This game is currently disabled."),
    "Seans topilmadi.": ("Сессия не найдена.", "Session not found."),
    "Bu seans allaqachon yakunlangan.": ("Эта игра уже завершена.", "This game is already finished."),
    "Natija tekshiruvdan o'tmadi.": ("Результат не прошёл проверку.", "The result failed verification."),
    "Natija tekshiruvdan o'tmadi (vaqt mos emas).": ("Результат не прошёл проверку (время).", "The result failed verification (timing)."),
    "To'lov hozircha sozlanmagan. Support'ga yozing.": ("Оплата пока не настроена. Напишите в поддержку.", "Payment is not set up yet. Contact Support."),
    "Kutilayotgan to'lov topilmadi. Avval paket tanlang.": ("Нет ожидающего платежа. Сначала выберите пакет.", "No pending payment. Choose a package first."),
    "Bu chek avval yuborilgan.": ("Этот чек уже отправляли.", "This receipt was already submitted."),
    "Tekshirilayotgan to'lovlaringiz ko'p. Javobni kuting.": ("У вас слишком много платежей на проверке. Дождитесь ответа.", "You have too many payments under review. Please wait."),
    "Xabar bo'sh yoki juda uzun.": ("Сообщение пустое или слишком длинное.", "The message is empty or too long."),
    "Javobni kuting, keyin yana yozing.": ("Дождитесь ответа, затем пишите снова.", "Wait for a reply before writing again."),
    # tarix
    "O'yin": ("Игра", "Game"), "Referal bonusi": ("Реферальный бонус", "Referral bonus"),
    "Buyurtma": ("Заказ", "Order"), "Qaytarildi": ("Возврат", "Refund"), "Admin": ("Админ", "Admin"),
    "Achko xaridi": ("Покупка очков", "Points purchase"),
    # yangi o'yinlar
    "🎁 Kunlik bonus": ("🎁 Ежедневный бонус", "🎁 Daily bonus"), "🎯 Vazifalar": ("🎯 Задания", "🎯 Tasks"),
    "Kunlik bonus": ("Ежедневный бонус", "Daily bonus"), "Vazifalar": ("Задания", "Tasks"), "Vazifa mukofoti": ("Награда за задание", "Task reward"),
    "{n}-kun": ("День {n}", "Day {n}"),
    "🎁 <b>Kunlik bonus</b>\nHar kuni kiring, mukofot oshib boradi. Bir kun o'tkazsangiz boshidan.":
        ("🎁 <b>Ежедневный бонус</b>\nЗаходите каждый день, награда растёт. Пропустите день — начнёте заново.",
         "🎁 <b>Daily bonus</b>\nCome back every day and the reward grows. Miss a day and it restarts."),
    "✅ Bugun olindi": ("✅ Сегодня получено", "✅ Claimed today"), "🎁 Olish: +{n}": ("🎁 Забрать: +{n}", "🎁 Claim: +{n}"),
    "🎯 <b>Kunlik vazifalar</b>": ("🎯 <b>Задания на сегодня</b>", "🎯 <b>Daily tasks</b>"),
    "3 marta o'ynang": ("Сыграйте 3 раза", "Play 3 times"), "3 xil o'yin o'ynang": ("Сыграйте в 3 разные игры", "Play 3 different games"),
    "O'yinlardan 100 achko yig'ing": ("Заработайте 100 очков в играх", "Earn 100 points from games"),
    "Bugungi bonus olingan. Ertaga qayting.": ("Сегодняшний бонус получен. Возвращайтесь завтра.", "Today's bonus is claimed. Come back tomorrow."),
    "Bu mukofot olingan.": ("Эта награда уже получена.", "This reward is already claimed."),
    "Vazifa hali bajarilmagan.": ("Задание ещё не выполнено.", "The task is not finished yet."),
    "Bronza": ("Бронза", "Bronze"), "Kumush": ("Серебро", "Silver"), "Oltin": ("Золото", "Gold"), "Platina": ("Платина", "Platinum"), "Olmos": ("Алмаз", "Diamond"),
    "Meva Ninja": ("Фруктовый ниндзя", "Fruit Ninja"), "Pichoq": ("Ножи", "Knife Hit"), "Krot urish": ("Крот", "Whack-a-mole"),
    "Galaktika": ("Галактика", "Galaxy"), "Poyga": ("Гонки", "Racing"), "Sakrash": ("Прыжки", "Jumper"),
    "Minora": ("Башня", "Tower"), "Minalar": ("Сапёр", "Minesweeper"), "X-O": ("Крестики-нолики", "Tic-tac-toe"),
    "🎮 <b>O'yinlar</b>\n👇 Chatda o'ynaladiganlar pastdagi tugmalarda, qolganlari ilovada.":
        ("🎮 <b>Игры</b>\n👇 Кнопки ниже — игры прямо в чате, остальные в приложении.",
         "🎮 <b>Games</b>\n👇 The buttons below are chat games, the rest are in the app."),
    "💣 <b>Minalar</b>\nKatakni oching, minaga tushmang. Ochildi: <b>{score}</b>/{total}":
        ("💣 <b>Сапёр</b>\nОткрывайте клетки, не попадите на мину. Открыто: <b>{score}</b>/{total}",
         "💣 <b>Minesweeper</b>\nOpen cells and avoid the mines. Opened: <b>{score}</b>/{total}"),
    "⭕ <b>X-O</b>\nSiz ❌, bot ⭕. Yutsangiz achko olasiz.":
        ("⭕ <b>Крестики-нолики</b>\nВы ❌, бот ⭕. За победу начисляются очки.",
         "⭕ <b>Tic-tac-toe</b>\nYou are ❌, the bot is ⭕. Win to earn points."),
    "💥 Mina!": ("💥 Мина!", "💥 Mine!"), "🎉 Yutdingiz!": ("🎉 Вы победили!", "🎉 You win!"),
    "😅 Bot yutdi.": ("😅 Победил бот.", "😅 The bot wins."), "🤝 Durang.": ("🤝 Ничья.", "🤝 Draw."),
    "⚙️ Admin": ("⚙️ Админ", "⚙️ Admin"),
}

GUIDE = {
    "uz": ("📖 <b>Qo'llanma</b>\n\n1️⃣ <b>Achko yig'ish:</b> o'yin o'ynang, do'st taklif qiling, promokod kiriting.\n"
           "2️⃣ <b>O'yinlar:</b> ilovada 14 ta o'yin, chatda 2048, Minalar va X-O. Har birida kunlik limit bor.\n"
           "3️⃣ <b>Achko sotib olish:</b> paket tanlang, kartaga pul o'tkazing, chek rasmini botga yuboring.\n"
           "4️⃣ <b>Do'kon:</b> Stars yoki Premium tanlang, username yozing. Admin bajaradi va xabar keladi.\n"
           "5️⃣ <b>Referal:</b> havolangizni ulashing.\n6️⃣ <b>Til va rang:</b> ⚙️ bo'limida.\n"
           "7️⃣ <b>Savol bo'lsa:</b> 🆘 Support."),
    "ru": ("📖 <b>Инструкция</b>\n\n1️⃣ <b>Как получить очки:</b> играйте, приглашайте друзей, вводите промокоды.\n"
           "2️⃣ <b>Игры:</b> 14 игр в приложении; в чате 2048, сапёр и крестики-нолики. У каждой дневной лимит.\n"
           "3️⃣ <b>Купить очки:</b> выберите пакет, переведите деньги на карту, отправьте фото чека в бот.\n"
           "4️⃣ <b>Магазин:</b> выберите Stars или Premium и укажите username. Админ выполнит и вы получите сообщение.\n"
           "5️⃣ <b>Рефералы:</b> делитесь своей ссылкой.\n6️⃣ <b>Язык и цвет:</b> раздел ⚙️.\n"
           "7️⃣ <b>Вопросы:</b> 🆘 Поддержка."),
    "en": ("📖 <b>Guide</b>\n\n1️⃣ <b>Earn points:</b> play games, invite friends, redeem promo codes.\n"
           "2️⃣ <b>Games:</b> 14 games in the app; 2048, Minesweeper and Tic-tac-toe in chat. Each has a daily limit.\n"
           "3️⃣ <b>Buy points:</b> choose a package, pay to the card, send a photo of the receipt to the bot.\n"
           "4️⃣ <b>Shop:</b> choose Stars or Premium and enter a username. An admin completes it and you get a message.\n"
           "5️⃣ <b>Referrals:</b> share your link.\n6️⃣ <b>Language & colour:</b> in ⚙️.\n"
           "7️⃣ <b>Questions:</b> 🆘 Support."),
}


def tr(lang: str | None, message: str, **values) -> str:
    found = T.get(message)
    if found and lang in ("ru", "en"):
        message = found[0 if lang == "ru" else 1]
    return message.format(**values) if values else message


def variants(message: str) -> set[str]:
    return {tr(lang, message) for lang in LANGS}
