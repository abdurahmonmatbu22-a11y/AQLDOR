# Aqldor — audit va tuzatishlar

Sana: 2026-12-09

## 1. Yakuniy holat

- **1-bosqich — baza sxemasi:** tayyor.
- **2-bosqich — `/start` va ro'yxatdan o'tish:** tayyor; jonli Telegram botda
  foydalanuvchi to'liq ro'yxatdan o'tdi va natija bazada tasdiqlandi.
- **3–8-bosqichlar:** hali amalga oshirilmagan.

Tekshiruvlar:

- To'liq test to'plami: **65 passed** (embedded PostgreSQL 18).
- `ruff check backend bot tests scripts`: xatosiz.
- `pip check`: xatosiz.
- Jonli healthcheck: bot heartbeat va DB sog'lom.
- Docker bu sandboxda mavjud emas; `docker compose up` runtime sinovi o'tkazilmagan.

## 2. Bu tuzatishda hal qilingan muammolar

### P0 — bot ishlamasligi va registratsiya

**Haqiqiy sabab:** handler'lar `start_or_resume_registration()` dan qaytgan
ichki `users.id` ni saqlash o'rniga keyingi qadmlarda Telegram ID ishlatayotgan
edi. `user_fsm_states.user_id` ichki ID ga FK bilan bog'langan, shuning uchun
holat topilmas, registratsiya ilgari ketmasdi.

**Yechim:**

- `BotUserMiddleware` Telegram ID ni ichki userga aylantiradi.
- Barcha registration handler va callback'lar `db_user.id` ishlatadi.
- `/start`, ism, telefon, sinf va confirm callback'ini o'z ichiga olgan
  dispatcher integratsion testi qo'shildi.
- FSM holati, user yozuvi va `registration_completed` event jonli bazada
  tekshirildi.

**Qo'shimcha tuzatishlar:**

- Rate-limit `updated_at` har xabarda yangilanadi (3 sekundlik oraliq ishlaydi).
- Rate-limit yozuvlari to'g'ri ichki ID bilan yaratiladi.
- Contact faqat o'ziga tegishli bo'lishi mumkin.
- Boshqa hisobda bor telefon rad etiladi.
- Bot faqat private chatda ishlaydi.
- Update'lar foydalanuvchi bo'yicha navbat bilan, foydalanuvchilar orasida
  parallel ishlanadi; bitta antispam kutishi hammasini to'xtatmaydi.

### P1 — migratsiya va barqarorlik

- Barcha migratsiyalar `schema_migrations` versiyasi bo'yicha bir marta
  qo'llanadi; `run_live_bot.py`, `init_db.sh` va Docker runner bir xil mantiqda.
- `003_account_integrity.sql` qo'shildi: tasdiqlangan telefon unique indeksi,
  `processed_updates` va `events` retention indekslari.
- DB `OperationalError` va uzilgan ulanishda 1/3/9 sekund qayta urinish.
- Qisqa timeoutli custom polling; 429 `retry_after`, 409 va tarmoq uzilishlari.
- Bot heartbeat va DB healthcheck skripti; Compose healthcheck ulandi.
- Polling/update task xatolari logga yoziladi.
- Graceful shutdown: polling, heartbeat, FSM cleanup, bot sessiyasi va DB pool.

### P2 — xavfsizlik va konfiguratsiya

- Token va DB paroli log/traceback hamda admin xabarlaridan redaksiya qilinadi.
- Compose standart `ilmzor` parolini olib tashladi; DB sozlamalari majburiy.
- Telefon normalized/verified model va migratsiyada.
- Qo'lda kiritilgan raqamlar hali unique emas; faqat tasdiqlangan raqam unique.

## 3. Oldingan hardening natijalari

Quyidagilar saqlanib, testlar bilan qo'llandi:

- `test_attempts` va server-side attempt service.
- `user_courses` va kursga yozilish.
- Submission ball/foiz va savol/test kaliti mosligi triggerlari.
- Savollari to'liq bo'lmagan testni ochish taqiqlanadi.
- `checker` service va attempt/resume/draft/duplicate/expiry testlari.
- Parallel `/start` uchun PostgreSQL upsert.

## 4. Hali bajarilmagan funksiyalar

Bular "xato" emas, 3–8-bosqichlarning hali yozilmagan funksiyalari:

- `/test`, `/reyt`, `/savol`, `/sozlama` va admin buyruqlari.
- Eslatma scheduler, kunlik limitlar va savol-javob thread mantiqi.
- FastAPI va saytga OTP/session kirish.
- Next.js landing, test, natija va share-image sahifalari.
- Admin dashboard, eksport, grafiklar va audit UI.
- Production load/soak test, backup/restore, Nginx/systemd va SSL sozlash.

## 5. Tavsiya etiladigan keyingi qadam

3-bosqich: `/test` va `/reyt` handlerlarini mavjud `test_attempts` va `checker`
service'lariga ulash. So'ng 4-bosqich — admin, eslatmalar va savol-javob.
Keyin API, sayt va admin panel.

2026-12-13 dan keyin yangi funksiya qo'shilmaydi; faqat test va tuzatish
bajariladi.
