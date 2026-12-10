# Aqldor — Supabase ulash

**Holat: ulangan va tekshirilgan.** Quyidagi qadamlar yangi muhit yaratish
yoki parolni yangilash uchun qo‘llanma.

## 1. Bazani tekshirish

SQL Editor'da `supabase_verify.sql` matnini ishga tushiring.

Kutilayotgan natija:

- 3 ta jadval;
- har birida `rls_enabled = true`;
- `001_initial` va `002_rls_security` versiyalari.

## 2. Ulanish satrini olish

1. Yuqoridagi **Connect** tugmasini bosing.
2. **ORMs** yoki **SQLAlchemy** bo‘limini tanlang.
3. **Session pooler** rejimini tanlang.
4. Ulanish satrini nusxalang.

Muhim: doimiy backend uchun **Session pooler (5432)** ishlatiladi.
Transaction pooler (6543) SQLAlchemy prepared statements bilan mos emas.

Namuna:

```text
postgresql://postgres.PROJECT_REF:PASSWORD@aws-0-REGION.pooler.supabase.com:5432/postgres
```

## 3. `.env` faylini yangilash

`.env` ga quyidagi qatorni qo‘shing yoki mavjudini yangilang:

```env
ACADEMY_DATABASE_URL=postgresql+asyncpg://postgres.PROJECT_REF:URL_ENCODED_PASSWORD@aws-0-REGION.pooler.supabase.com:5432/postgres?ssl=require
```

Qoidalar:

- `postgresql://` → `postgresql+asyncpg://`.
- Paroldagi maxsus belgilarni URL encoding qiling (`@` → `%40`, `#` → `%23`,
  `:` → `%3A` va hokazo).
- Parolni chatga yubormang.
- `.env` fayli `0600` ruxsatida qolishi kerak.

## 4. Backend'ni qayta ishga tushirish

```bash
/tmp/ilmzor-venv/bin/python scripts/run_academy_api.py
```

Skript `.env` dagi `ACADEMY_DATABASE_URL` bo‘lsa lokal PostgreSQL o‘rniga
Supabase'ga ulanadi, migratsiyalarni tekshiradi va RLS'ni verify qiladi.

## 5. Tekshirish

```bash
curl http://127.0.0.1:8012/healthz
```

Keyin sayt va bot qayta ishga tushiriladi. Ulanish paroli loglarga yozilmaydi.
