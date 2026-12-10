# Aqldor — sayt holati

**Sana:** 2026-12-09  
**Shiori:** Sodda tushuncha, aniq natija, tizimli o‘sish.

## Tayyor bo‘lgan funksiyalar

- Aqldor logotipi va boshqariladigan navy–mint dizayn tizimi.
- Bosh sahifa, SAT markazi, dinamik fanlar, kutubxona va ma’lumotlar markazi.
- SAT Math: 6 mavzu, nazariya, formula, misol va 5 talik mashq.
- SAT Vocabulary: kartochkalar, talaffuz, qidiruv va test.
- Real Test Exam: 4 modul, alohida taymer, savol navigatsiyasi, to‘liq ekran,
  Desmos Graphing/Scientific va offline kalkulyator.
- Maxsus testlar: serverda baholanadi, natija va javoblar tahlili saqlanadi.
- Xodimlar ofisi: TXT, MD, DOCX, PDF va JSON dan test importi; `+C)` javob
  belgisi, oldindan ko‘rish, admin nashri yoki teacher tasdig‘iga yuborish.
- Kutubxona va admin tasdiqlash orqali buyurtma.
- Kabinet: progress, streak, mastery, bilim xaritasi, buyurtmalar va natijalar.
- Admin/CRM: foydalanuvchi rollari va bloklash, buyurtmalar, kontent, testlar,
  dizayn, reklama, media va amallar jurnali.
- Rol darajalari: `student`, `teacher`, `admin`, `superadmin`.
- FastAPI, Supabase PostgreSQL va RLS himoyasi.
- Telegram orqali bir martalik, 10 daqiqalik login havolasi.
- HttpOnly, DB-backed web session va logout.
- Botda `/akademiya` buyrug‘i va «Saytga kirish» tugmasi.
- Saytda alohida parol yoki ro‘yxatdan o‘tish formasi yo‘q.

## Kirish oqimi

1. Foydalanuvchi @aqldor_bot da `/akademiya` yuboradi.
2. Ro‘yxatdan o‘tmagan bo‘lsa, mavjud Telegram ro‘yxatdan o‘tish davom etadi.
3. Ro‘yxatdan o‘tgach, «Aqldor saytiga kirish» tugmasi chiqadi.
4. Bot API orqali 10 daqiqalik, bir martalik havola yaratadi.
5. Sayt havolani tekshiradi, session cookie beradi va kabinetni ochadi.
6. Eski havola ikkinchi marta ishlatilmaydi.

## Test va baholash qoidalari

- Dars mastery mezoni: kamida **4/5 (80%)**.
- Real Test Exam: foiz × **16**, maksimal **1600** ball.
- SAT Math/Vocabulary: foiz × **8**.
- Boshqa maxsus testlar: to‘g‘ri javob soni va foiz ko‘rsatiladi.
- Bu ballar Aqldor ichki taxminiy natijasi bo‘lib, rasmiy College Board bali emas.
- Ommaviy API va brauzer paketida javob kaliti/yechim bo‘lmaydi.
- Javoblar faqat serverda tekshiriladi; yopiq yoki tasdiqlanmagan test
  ochildigi yo‘q.

## Admin va xodim oqimi

- `/admin`: faqat `admin` yoki `superadmin`.
- `/ofis`: `admin`, `superadmin` yoki `teacher`.
- Teacher test yuklaganda test `pending` holatda saqlanadi.
- Admin testni `approved`, `rejected` yoki yashirin qila oladi.
- Bloklangan foydalanuvchining sessionlari bekor qilinadi.
- Dizayn drawerida preset, ranglar, burchak, shrift, fon rasmi va JSON
  import/eksport mavjud.
- Reklama matni, rasm/video va tugma havolasi admin tomonidan boshqariladi.
- Media serverda saqlanadi va `/api/media/{key}` orqali beriladi.

## Ishga tushirish

### Sandbox/preview

```bash
/tmp/ilmzor-venv/bin/python scripts/run_academy_api.py
cd web && npm install && npm run build
node .next/standalone/server.js
/tmp/ilmzor-venv/bin/python scripts/run_live_bot.py
```

Standalone rejimda `public` va `.next/static` papkalarini
`.next/standalone/` ichiga ko‘chirish kerak.

### Docker

```bash
docker compose up --build -d academy-api academy-web bot
```

Docker runtime bu sandboxda sinovdan o‘tmagan.

## Tekshiruvlar (2026-12-09)

- To‘liq Python to‘plami: **67 passed**.
- `ruff check academy bot backend tests scripts`: xatosiz.
- `python -m compileall`: xatosiz.
- `npm run typecheck` va `npm run build`: muvaffaqiyatli.
- Chromium’da desktop/mobile bosh sahifa, SAT, admin, ofis, kabinet,
  dizayn drawer va kalkulyatorli imtihon ekranlari tekshirildi.
- DOCX/PDF import, teacher→admin tasdiqlash, maxsus test scoring, media,
  buyurtma, rol/blok va admin APIlari jonli smoke testdan o‘tdi.
- Sayt sahifalarida gorizontal overflow va JavaScript xatosi aniqlanmadi.
- Test ma’lumotlari tozalandi.

## Supabase holati

**Ulangan va tekshirilgan.** `004_platform.sql` Supabase’ga qo‘llandi va
RLS/teacher roli verificationdan o‘tdi. 9 ta akademiya jadvali mavjud:
foydalanuvchilar, login tokenlari, sessionlar, dars urinishlari, progress,
buyurtmalar, sayt holati, media va admin amallari.

Yangi muhit yaratishda `supabase_ziyoacademy_schema.sql` faylini SQL Editor’da
ishga tushiring yoki `scripts/migrate_academy.py` orqali migratsiya qiling.

Backend `postgres` ulanishi orqali ishlaydi, RLS uni to‘smaydi. Supabase
`anon` va `authenticated` API kalitlari orqali akademiya jadvallari yopiq.

## Public deployment

Hozircha sayt Arena preview va Supabase bazasi bilan ishlaydi; production
domenga deploy qilinmagan. Telegram’dagi havola uchun haqiqiy public domen
kerak. Batafsil ko‘rsatmalar: `DEPLOY.md`.
