/* Mini App tarjimalari: o'zbekcha matn -> [ruscha, inglizcha]. */
let LANG = 'uz';
const TR = {
  'Asosiy': ['Главная', 'Home'], 'O\'yinlar': ['Игры', 'Games'], 'Reyting': ['Рейтинг', 'Top'], 'Do\'kon': ['Магазин', 'Shop'], 'Profil': ['Профиль', 'Profile'],
  'Internet aloqasini tekshiring.': ['Проверьте интернет.', 'Check your connection.'], 'Server xatosi.': ['Ошибка сервера.', 'Server error.'], 'Xatolik': ['Ошибка', 'Error'],
  'Yuklanmoqda...': ['Загрузка...', 'Loading...'], '← Orqaga': ['← Назад', '← Back'],
  'Achko balansi': ['Баланс очков', 'Points balance'], 'Reytingda {n}-o\'rin': ['Место в рейтинге: {n}', 'Rank #{n}'], 'achko': ['очков', 'points'],
  'Sotib olish': ['Купить', 'Buy'], 'Referal': ['Рефералы', 'Referrals'], 'Support': ['Поддержка', 'Support'], 'Qo\'llanma': ['Инструкция', 'Guide'],
  'Til va rang': ['Язык и цвет', 'Language & colour'], 'Promokod': ['Промокод', 'Promo code'], 'Kodni kiriting': ['Введите код', 'Enter code'], 'Faollashtirish': ['Активировать', 'Redeem'],
  '+{n} achko!': ['+{n} очков!', '+{n} points!'], 'Rekord': ['Рекорд', 'Best'], 'Bugun': ['Сегодня', 'Today'],
  'Majburiy obuna': ['Обязательная подписка', 'Subscription required'], '✅ Obuna bo\'ldim': ['✅ Я подписался', '✅ I subscribed'],
  'Hali barcha kanallarga obuna bo\'lmadingiz.': ['Вы ещё не подписались на все каналы.', 'You have not joined all channels yet.'],
  'TOP 100 achko': ['ТОП 100 очки', 'TOP 100 points'], 'TOP 50 referal': ['ТОП 50 рефералы', 'TOP 50 referrals'], 'Hali hech kim yo\'q.': ['Пока никого нет.', 'Nobody yet.'],
  'Stars va Premium': ['Stars и Premium', 'Stars & Premium'], 'Achko olish': ['Купить очки', 'Get points'],
  'Kimga?': ['Кому?', 'For whom?'], '1 Stars = 5 000 achko. Buyurtmani admin bajaradi.': ['1 Stars = 5 000 очков. Заказ выполняет админ.', '1 Stars = 5,000 points. An admin completes the order.'],
  '1 oylik Premium': ['Premium на 1 месяц', '1-month Premium'], 'Premium 1 oy': ['Premium 1 мес', 'Premium 1 mo'], 'Buyurtmalarim': ['Мои заказы', 'My orders'], 'Buyurtma yo\'q.': ['Заказов нет.', 'No orders.'],
  'Kutilmoqda': ['Ожидает', 'Pending'], 'Bajarilmoqda': ['Выполняется', 'In progress'], 'Bajarildi': ['Выполнен', 'Completed'], 
  'Username kiriting.': ['Введите username.', 'Enter a username.'], 'Achko yetarli emas.': ['Недостаточно очков.', 'Not enough points.'],
  '{user} uchun {n} achkoga buyurtma berasizmi?': ['Заказать для {user} за {n} очков?', 'Order for {user} for {n} points?'], 'Buyurtma qabul qilindi!': ['Заказ принят!', 'Order accepted!'],
  'Paketni tanlang, ko\'rsatilgan kartaga to\'lang va chek rasmini botga yuboring.': ['Выберите пакет, переведите на указанную карту и отправьте фото чека боту.', 'Choose a package, pay to the card shown and send a photo of the receipt to the bot.'],
  '{n} so\'m': ['{n} сум', '{n} UZS'], 'To\'lovlarim': ['Мои платежи', 'My payments'], 'To\'lov yo\'q.': ['Платежей нет.', 'No payments.'],
  'Chek kutilmoqda': ['Ждём чек', 'Waiting for receipt'], 'Tekshirilmoqda': ['На проверке', 'Under review'], 'Tasdiqlandi': ['Подтверждён', 'Approved'], 'Rad etildi': ['Отклонён', 'Rejected'],
  'To\'lov #{id}': ['Платёж #{id}', 'Payment #{id}'], 'Kartaga o\'tkazing': ['Переведите на карту', 'Transfer to card'], 'Nusxalash': ['Копировать', 'Copy'], 'Nusxalandi': ['Скопировано', 'Copied'],
  'Belgilab nusxalang.': ['Выделите и скопируйте.', 'Select and copy.'],
  'So\'ng chek skrinshotini botga rasm qilib yuboring.': ['Затем отправьте скриншот чека боту как фото.', 'Then send a screenshot of the receipt to the bot as a photo.'],
  'Botni ochish': ['Открыть бота', 'Open the bot'], '{amount} achko uchun {price} so\'mlik to\'lov yaratilsinmi?': ['Создать платёж на {price} сум за {amount} очков?', 'Create a {price} UZS payment for {amount} points?'],
  'Do\'stlarni taklif qiling': ['Приглашайте друзей', 'Invite friends'], 'har bir yangi do\'st uchun': ['за каждого нового друга', 'for every new friend'],
  'Havolani ulashing': ['Поделитесь ссылкой', 'Share your link'], 'Do\'stingiz botga kiradi': ['Друг запускает бота', 'Your friend starts the bot'], 'Sizga achko qo\'shiladi': ['Вам начисляются очки', 'You get the points'],
  'Taklif qilingan': ['Приглашено', 'Invited'], 'Tasdiqlangan': ['Подтверждено', 'Confirmed'], 'Ishlangan': ['Заработано', 'Earned'], '📤 Ulashish': ['📤 Поделиться', '📤 Share'],
  'O\'rin': ['Место', 'Rank'], 'Balans': ['Баланс', 'Balance'], 'Achkolar tarixi': ['История очков', 'Points history'], 'Hozircha bo\'sh.': ['Пока пусто.', 'Nothing yet.'],
  'Referal bonusi': ['Реферальный бонус', 'Referral bonus'], 'Buyurtma': ['Заказ', 'Order'], 'Qaytarildi': ['Возврат', 'Refund'], 'Admin': ['Админ', 'Admin'], 'Achko xaridi': ['Покупка очков', 'Points purchase'],
  '⚙️ Admin panel': ['⚙️ Админ-панель', '⚙️ Admin panel'],
  'Savolingizni yozing, admin javob beradi.': ['Напишите вопрос, админ ответит.', 'Write your question and an admin will reply.'], 'Xabar matni': ['Текст сообщения', 'Your message'],
  'Yuborish': ['Отправить', 'Send'], 'Yuborildi': ['Отправлено', 'Sent'], 'Siz': ['Вы', 'You'],
  'Til': ['Язык', 'Language'], 'Rang': ['Цвет', 'Colour'],
  'Zumrad': ['Изумруд', 'Emerald'], 'Okean': ['Океан', 'Ocean'], 'Binafsha': ['Фиолет', 'Violet'], 'Shafaq': ['Закат', 'Sunset'], 'Atirgul': ['Роза', 'Rose'], 'Oltin': ['Золото', 'Gold'],
  // qo'llanma
  'Achko yig\'ish': ['Как получить очки', 'Earn points'], 'O\'yin o\'ynang, do\'st taklif qiling yoki promokod kiriting.': ['Играйте, приглашайте друзей или вводите промокоды.', 'Play games, invite friends or redeem promo codes.'],
  'Ilovada 11 ta o\'yin, chatda 2048, Minalar va X-O. Har birida kunlik limit bor.': ['11 игр в приложении; в чате 2048, сапёр и крестики-нолики. У каждой дневной лимит.', '11 games in the app; 2048, Minesweeper and Tic-tac-toe in chat. Each has a daily limit.'],
  'Galaktika': ['Галактика', 'Galaxy'], 'Poyga': ['Гонки', 'Racing'], 'Sakrash': ['Прыжки', 'Jumper'], 'Minora': ['Башня', 'Tower'],
  'Barmoq bilan suring': ['Ведите пальцем', 'Drag with your finger'], 'Tushirish uchun bosing': ['Нажмите, чтобы поставить', 'Tap to drop'], 'Yangi': ['Новый', 'New'],
  'Achko sotib olish': ['Покупка очков', 'Buying points'], 'Paket tanlang, kartaga to\'lang, chek rasmini botga yuboring. Admin tasdiqlaydi.': ['Выберите пакет, оплатите на карту, отправьте фото чека боту. Админ подтвердит.', 'Pick a package, pay to the card, send the receipt photo to the bot. An admin confirms.'],
  'Stars yoki Premium tanlang va username yozing. Admin bajargach xabar keladi.': ['Выберите Stars или Premium и укажите username. После выполнения придёт сообщение.', 'Choose Stars or Premium and enter a username. You are notified once it is done.'],
  'Havolangizni ulashing, yangi do\'st uchun achko olasiz.': ['Делитесь ссылкой и получайте очки за новых друзей.', 'Share your link and earn points for new friends.'],
  'Savol bo\'lsa Support bo\'limiga yozing.': ['Есть вопросы — напишите в поддержку.', 'Questions? Write to Support.'],
  // o'yin ekrani
  '{size} natija = {reward} achko · kunlik limit {limit}': ['{size} очк. счёта = {reward} очков · лимит в день {limit}', '{size} score = {reward} points · daily limit {limit}'],
  '▶ Boshlash': ['▶ Старт', '▶ Start'], '⏹ Yakunlash': ['⏹ Завершить', '⏹ Finish'], '↻ Qayta boshlash': ['↻ Заново', '↻ Restart'],
  'Natija bu yerda ko\'rinadi.': ['Здесь появится результат.', 'Your result appears here.'], 'O\'yin tarixi': ['История игр', 'Game history'], 'Hali o\'ynalmagan.': ['Ещё не играли.', 'Not played yet.'],
  'O\'yin ketmoqda...': ['Игра идёт...', 'Playing...'], 'Natija tekshirilmoqda...': ['Проверяем результат...', 'Checking the result...'],
  'Natija': ['Счёт', 'Score'], 'Mukofot': ['Награда', 'Reward'], 'Kunlik limitga yetildi.': ['Дневной лимит достигнут.', 'Daily limit reached.'],
  'Qayta yuborish': ['Отправить ещё раз', 'Retry'], 'O\'yin saqlanmaydi. Chiqasizmi?': ['Игра не сохранится. Выйти?', 'The game will not be saved. Leave?'],
  // o'yin ichidagi yozuvlar
  'Uchish uchun bosing': ['Нажмите, чтобы лететь', 'Tap to fly'], 'Keyingi': ['Далее', 'Next'], 'Qatorlar': ['Линии', 'Lines'], 'Jon': ['Жизни', 'Lives'], 'Bloklar': ['Блоки', 'Blocks'],
  'Vaqt': ['Время', 'Time'], 'Yurish': ['Ходы', 'Moves'], 'Suring yoki tugmalarni bosing': ['Свайпайте или жмите кнопки', 'Swipe or use buttons'],
};
function T(key, vars) {
  const row = TR[key];
  let text = row && LANG !== 'uz' ? row[LANG === 'ru' ? 0 : 1] : key;
  for (const k in vars || {}) text = text.split('{' + k + '}').join(vars[k]);
  return text;
}
