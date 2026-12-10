# Aqldor Bot + Aqldor Academy

Aqldor — mavjud Aqldor Telegram boti bilan ishlaydigan alohida o‘quv platformasi.
FastAPI backend, Next.js web va Supabase PostgreSQL bir tizimda ishlaydi.

**Holat (2026-12-09):** Aqldor sayti, Telegram login, SAT Math/Vocabulary,
4 modullik imtihon, maxsus testlar, kalkulyatorlar, kutubxona, kabinet,
xodimlar ofisi va admin/CRM tayyor. `004_platform` migratsiyasi Supabase’ga
qo‘llangan. Batafsil holat: `AQLDOR.md`, reja: `AQLDOR_REJA.md`,
foydalanuvchi qo‘llanmasi: `AQLDOR_QOLLANMA.md`.

## Aqldor funksiyalari

- Telegram orqali bir martalik login va HttpOnly DB-backed session.
- 6 kurs yo‘nalishi, darslar, 5 mashq, hint va 4/5 mastery.
- SAT Math, Vocabulary va 1600 ballik 4 modullik imtihon.
- Desmos Graphing/Scientific va offline graphing/scientific kalkulyator.
- Serverda baholanadigan maxsus testlar va natija tahlili.
- TXT/MD/DOCX/PDF/JSON test importi va teacher→admin tasdiqlash.
- Dinamik fanlar, kitoblar, buyurtmalar va kabinet progressi.
- Admin rollari/bloklash, kontent, testlar, dizayn, reklama, media va audit.
- 9 ta RLS himoyalangan akademiya jadvali.

## Aqldor boti

- aiogram 3.34, private chat.
- `/start` va 4 qadamli ro‘yxatdan o‘tish: ism, telefon, sinf, tasdiqlash.
- DB-backed FSM, update idempotency, antispam va blocked-user middleware.
- Qisqa timeoutli custom polling, 429/409 va tarmoq uzilishlari boshqaruvi.
- Bot heartbeat, healthcheck, aylanadigan log va maxfiy ma’lumot redaksiyasi.
- `/akademiya` buyrug‘i Aqldor login oqimini boshlaydi.

Muhim qoida: `users.id` ichki ID, `users.telegram_id` Telegram ID. Bot
service’lari ichki `users.id` bilan ishlaydi.

## Loyiha tuzilishi

```text
academy/              FastAPI Aqldor API, modellar, migratsiyalar va testlar
web/                  Next.js 14 web sayt
bot/                  Aqldor Telegram bot
backend/              Aqldor SQLAlchemy modellar va service’lar
db/migrations/        Aqldor migratsiyalari
scripts/              Migratsiya, healthcheck va sandbox ishga tushirish
supabase_ziyoacademy_schema.sql   Qo‘lda Supabase sxemasi
Dockerfile.api        API image
render.yaml           Render blueprint
DEPLOY.md             Production joylashtirish
```

## Ishga tushirish

### Python muhit

```bash
python3 -m venv .venv
source .venv/bin/activate
pip install -r requirements.txt
cp .env.example .env
```

`.env` da PostgreSQL, Telegram va Aqldor maxfiy qiymatlarini belgilang.
`.env`, token va parollar Git’ga qo‘shilmaydi.

### Aqldor API va web

```bash
python scripts/migrate_academy.py
python scripts/run_academy_api.py
cd web
npm install
npm run build
node .next/standalone/server.js
```

Standalone web uchun `public` va `.next/static` papkalarini
`.next/standalone/` ichiga ko‘chiring. `API_INTERNAL_URL` browser’da ishlatilmaydi;
u server-rendered fetch va Next.js `/api` rewrite uchun mo‘ljallangan.

### Docker

```bash
docker compose up --build -d bot
```

Compose konfiguratsiyasi mavjud, ammo Docker runtime bu sandboxda sinovdan
o‘tmagan.

## Tekshiruvlar

```bash
TEST_DATABASE_URL=postgresql://user:password@localhost:5432/ilmzor_test pytest -q
ruff check academy bot backend tests scripts
python -m compileall -q academy bot backend scripts
cd web && npm run typecheck && npm run build
```

Oxirgi natija: **67 Python test passed**, Ruff/compileall xatosiz,
Next.js typecheck/build muvaffaqiyatli. Desktop/mobil Chromium smoke testlari
va admin/office/custom-test oqimlari tekshirilgan.

## Production

- Vercel: Next.js web.
- Render yoki VPS: FastAPI API va Telegram bot.
- Supabase: PostgreSQL.
- HTTPS domen va `ACADEMY_COOKIE_SECURE=true` majburiy.
- Telegram tokeni avval chatga tashlganligi uchun BotFather’da yangilang.
- Batafsil ko‘rsatmalar: `DEPLOY.md`.

## Keyingi ishlar

To‘liq kurs/mavzu/dars CRUD va video darslar, Click/Payme/Uzum to‘lovlari,
obuna/promo/referral, kengaytirilgan analitika, Excel eksport, production
domen va monitoring. Tayyor bo‘lmagan funksiyalar “ishlaydi” deb belgilanmaydi.
