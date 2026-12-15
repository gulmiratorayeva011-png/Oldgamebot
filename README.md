# 🎮 Telegram Game & Reward Bot

16 ta o'yin, kunlik bonus va vazifalar, darajalar, fon effektlari, rangli tugmalar, botning o'zida admin panel, achko tizimi, Stars/Premium buyurtmalari, achko sotib olish, referal, reyting, promokod, support,
buyurtma kanali, majburiy obuna, 3 til (uz/ru/en), 6 rang mavzusi va admin panel.

## Yangilash (bot allaqachon Railway'da ishlayotgan bo'lsa)
`gamebot-v4.zip` ni Codespaces'ga yuklang va terminalda:

```bash
unzip -o gamebot-v4.zip && rm gamebot-v4.zip && git add -A && git commit -m "v4" && git push
```

Railway o'zi qayta deploy qiladi. Baza saqlanadi (`002`–`004` migratsiyalari yangi ustun, jadval va o'yinlarni qo'shadi).
Variables o'zgarmaydi. Keyin botga `/start` yuboring.

## Yangilanishdan keyin sozlash (Super Admin)
1. `/admin` → **To'lov sozlamasi**: karta raqami, karta egasi, paketlar.
2. Buyurtma kanali: kanal ochib, botni **administrator** qiling va shu yerga `@kanal` yozing.
3. Support javoblari: bot xabaridagi **Javob yozish** tugmasi yoki admin paneldagi **Support** bo'limi.
4. To'lovlar: chek kelganda **bank ilovasida pul tushganini tekshirib**, keyin tasdiqlang. Skrinshot soxta bo'lishi mumkin.

Admin panel va adminlarga boradigan xabarlar o'zbek tilida.
Python 3.12, Aiogram 3, FastAPI, PostgreSQL, SQLAlchemy, Alembic, HTML/CSS/JS, Docker.

## 1. Oldindan tayyorlang
1. **@BotFather** → `/newbot` → **token**ni saqlang. Tokenni hech kimga bermang.
2. **@userinfobot** → o'zingizning **ID** raqamingiz.
3. GitHub va Railway (railway.com) hisoblari. Railway bepul sinovdan keyin pullik bo'lishi mumkin.

## 2. GitHub'ga yuklash (Android telefondan)
**Muhim:** Railway ZIP faylni o'zi ochmaydi. Repozitoriy ildizida `Dockerfile`, `start.sh`, `main.py`,
`requirements.txt` alohida fayl bo'lib ko'rinishi kerak.

1. github.com (brauzerda "Desktop site" yoqing) → **New repository** → *Private* → "Add a README" → Create.
2. **Add file → Create new file**. Fayl nomiga aynan `.github/workflows/unpack.yml` yozing va ichiga quyidagini joylang:

```yaml
name: ZIP ochish
on:
  push:
    paths: ["*.zip"]
  workflow_dispatch:
permissions:
  contents: write
jobs:
  unpack:
    runs-on: ubuntu-latest
    steps:
      - uses: actions/checkout@v4
      - run: |
          set -e
          zip=$(ls *.zip | head -n 1)
          unzip -o "$zip"
          rm "$zip"
          git config user.name "github-actions"
          git config user.email "github-actions@users.noreply.github.com"
          git add -A
          git commit -m "ZIP ochildi"
          git push
```

3. **Commit changes**.
4. **Add file → Upload files** → `gamebot-v4.zip` → **Commit changes**.
5. **Actions** bo'limida yashil belgi chiqishini kuting (1 daqiqacha), keyin **Code** sahifasini yangilang.
   `Dockerfile`, `main.py`, `start.sh` ko'rinsa, tayyor.

Agar Actions "permission denied" bersa: **Settings → Actions → General → Workflow permissions →
Read and write permissions** → Save, so'ng Actions'da "Re-run jobs".

## 3. Railway'da ishga tushirish
1. Railway → **New Project → Deploy from GitHub repo** → repozitoriyni tanlang.
2. Loyiha ichida **+ Create → Database → PostgreSQL**.
3. Bot xizmati → **Variables**:

| Nom | Qiymat |
|---|---|
| `BOT_TOKEN` | BotFather tokeni |
| `SUPER_ADMIN_ID` | ID raqamingiz |
| `DATABASE_URL` | `${{Postgres.DATABASE_URL}}` |
| `PORT` | `8000` |

4. **Settings → Networking → Generate Domain** (port `8000`).
5. **Deploy / Redeploy** bosing. Domen yaratilmasdan birinchi urinish xato berishi tabiiy.
   Build log'ida "Using detected Dockerfile" yozuvi chiqishi kerak ("Railpack" emas).
6. `https://DOMENINGIZ/health` ochilganda `{"status":"ok"}` chiqishi kerak.
7. Botga `/start`, keyin `/admin` yuboring.

Faqat **bitta nusxa (1 replica)** ishlating va shu token bilan boshqa joyda botni yoqmang.

### Xatolar
| Xabar | Sababi va yechimi |
|---|---|
| `start.sh not found`, `Railpack could not determine...` | Fayllar repozitoriy ildizida emas. 2-bo'limni bajaring. Fayllar ichki papkada bo'lsa: Settings → Source → **Root Directory**ga papka nomini yozing. |
| `XATO: ...` bilan boshlangan qator | Ko'rsatilgan o'zgaruvchini Variables'da to'g'rilang. |
| `Unauthorized` | `BOT_TOKEN` noto'g'ri. |
| `Conflict: terminated by other getUpdates` | Shu token bilan boshqa joyda bot ishlayapti, uni o'chiring. |

Settings → Deploy → **Custom Start Command** bo'sh bo'lsin yoki `sh start.sh` bo'lsin.

## 4. Admin panel
`/admin` (yoki pastdagi **⚙️ Admin** tugmasi) → panel botning o'zida ochiladi: statistika, buyurtmalar,
to'lovlar, support, foydalanuvchilar, xabar yuborish, promokod, kanallar, o'yinlar, adminlar, sozlamalar,
jurnal, backup. **Web admin panel** tugmasi Mini App ko'rinishini ochadi.

Yangi buyurtma kelganda adminga **✅ Bajarildi / ⏳ Kutilmoqda / ❌ Rad etildi** tugmalari bilan xabar boradi.
Rad etilsa achko foydalanuvchiga qaytadi.

Tugma ranglari (ko'k, yashil, qizil) faqat yangi Telegram versiyalarida ko'rinadi.

| Rol | Standart ruxsatlar |
|---|---|
| Super Admin | hammasi, jumladan adminlar va backup |
| moderator | statistika, foydalanuvchilar, bloklash, promokod, kanallar |
| operator | statistika, foydalanuvchilar, buyurtmalar, achko to'lovlari, support |
| support | foydalanuvchilarni ko'rish, support javoblari |

Har bir adminning ruxsatini alohida belgilash mumkin.

- **Majburiy kanal:** avval botni kanalga **administrator** qiling, keyin *Kanallar* bo'limidan qo'shing.
- **Promokod e'loni:** *Sozlamalar* → "E'lon kanali"ga `@kanal` yozing (bot u yerda admin bo'lsin).
- **Rasmli xabar:** botga rasm yuboring, qaytgan ID'ni "Rasm" maydoniga qo'ying yoki https havola yozing.

## 5. Mukofotlar (admin o'zgartira oladi)
| O'yin | Qoida | Kunlik limit |
|---|---|---|
| Tetris | 100 natija = 5 | 500 |
| Flappy Bird | 1 to'siq = 2 | 500 |
| Snake | 1 olma = 2 | 500 |
| 2048 | 500 natija = 5 | 500 |
| Ping Pong | 1 ochko = 3 | 300 |
| Breakout | 5 blok = 2 | 400 |
| Memory | 1 juftlik = 2 | 160 |
| Galaktika | 1 dushman = 1 | 400 |
| Poyga | 1 mashina = 2 | 400 |
| Sakrash | 5 pog'ona = 2 | 400 |
| Minora | 1 qavat = 2 | 300 |
| Meva Ninja | 1 meva = 1 | 150 |
| Pichoq | 1 pichoq = 2 | 150 |
| Krot urish | 1 krot = 1 | 150 |
| Minalar (chatda) | 1 katak = 2 | 200 |
| X-O (chatda) | 1 yutuq = 20 | 200 |

Bir foydalanuvchi o'yinlardan kuniga ko'pi bilan 5210 achko oladi; bonus va vazifalar bilan 5410 gacha
(standart sozlamada). Kamaytirish: admin panel → *Sozlamalar* va *O'yinlar*.

**Kunlik bonus:** 7 kunlik qator 20, 30, 40, 50, 60, 70, 100 (kun o'tkazilsa boshidan).
**Kunlik vazifalar:** 3 marta o'ynash (20), 3 xil o'yin (30), o'yinlardan 100 achko (50).
**Darajalar:** Bronza, Kumush (5 000), Oltin (25 000), Platina (100 000), Olmos (500 000 yig'ilgan achko).
**Fon effekti** (Mini App → Profil → Til va rang): Shafaq nuri, Yulduzlar, Pufakchalar, Qor, O'chirilgan.
Effekt ranglari tanlangan mavzuga mos. Telegram chat fonini bot o'zgartira olmaydi; botda bayramona
xabar effekti ishlatiladi (Telegram qabul qilmasa, xabar oddiy yuboriladi).

## 6. Do'kon
1 Stars = 5000 achko. Paketlar: 50, 100, 200, 300, 500, 1000. 1 oylik Premium = 1 500 000.
Yuborish **qo'lda**: admin Stars/Premiumni o'zi yuboradi va buyurtmani "Bajarildi" qiladi.
Bot API boshqa odamga Stars o'tkazish va 1 oylik Premium sovg'a qilishni bermaydi.

## 7. Xavfsizlik va cheklovlar
- Har bir so'rov Telegram `initData` imzosi bilan tekshiriladi.
- Server o'yinni bosishlar tarixidan qaytadan hisoblaydi, vaqtni tekshiradi.
- Balans o'zgarishlari atomik va takrorlanmas kalit bilan.
- Yozilgan **avtomatik o'ynovchi dastur**ni to'liq aniqlab bo'lmaydi; asosiy himoya kunlik limit.
  Katta buyurtmani bajarishdan oldin foydalanuvchi tarixini ko'ring.
- Soxta akkauntlar referal yig'ishi mumkin; majburiy obuna buni qisman qiyinlashtiradi.

## 8. Backup
Har 24 soatda (server uzluksiz ishlasa) Super Adminga fayl yuboriladi; admin paneldan ham olish mumkin.
Bo'sh bazaga tiklash: `python -m database.restore backup-....json.gz`

## 9. Kompyuterda ishga tushirish (Docker)
`.env.example` → `.env`, to'ldiring (`WEBAPP_URL` https bo'lishi shart), so'ng `docker compose up --build`.

## 10. Testlar
`node tests/test_engines.js`, `python -m tests.test_backend`, `python -m tests.test_flow`, `python -m tests.test_ui`
(mahalliy PostgreSQL "trust" rejimida: `PGHOST`, `PGPORT`, `PGUSER`; UI testi uchun `playwright`).

## Tuzilish
`main.py` ishga tushirish · `bot/` · `backend/` · `miniapp/` · `admin/` · `database/` · `games/` ·
`services/` · `config/` · `migrations/` · `tests/`
