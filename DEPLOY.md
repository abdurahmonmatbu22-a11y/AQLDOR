# Aqldor — internetga chiqarish

Aqldor uchun tavsiya etilgan tuzilma:

- **Vercel:** Next.js web sayt.
- **Render yoki VPS:** FastAPI API va Telegram bot.
- **Supabase:** PostgreSQL bazasi.

> Muhim: Supabase sayt hostingi emas. U faqat baza/backend xizmati.
> Render’ning bepul web rejasi vaqtincha uxlab qolishi mumkin; background worker
> odatda pulli rejada bo‘ladi. Doimiy ishlash uchun arzon VPS + Docker Compose
> eng barqaror variant.

## 1. Kodni GitHub’ga qo‘yish

1. GitHub’da `aqldor` nomli repository yarating.
2. `aqldor-deploy.zip` arxivini kompyuteringizda oching.
3. Ichidagi fayllarni repository’ga yuklang.
4. `.env`, parollar, tokenlar va `node_modules` ni yuklamang.

Git bilan:

```bash
git init
git add .
git commit -m "Aqldor initial deployment"
git branch -M main
git remote add origin https://github.com/USERNAME/aqldor.git
git push -u origin main
```

## 2. API’ni Render’ga joylash

Render’da yangi **Blueprint** yarating va GitHub repository’ni tanlang.
`render.yaml` ikkita xizmat yaratadi:

- `aqldor-api` — web service;
- `aqldor-bot` — background worker.

Quyidagi maxfiy qiymatlarni Render’da `sync: false` maydonlariga kiriting:

### API

```env
ACADEMY_DATABASE_URL=<Supabase session pooler URL>
ACADEMY_BOT_API_KEY=<uzun tasodifiy sir>
ACADEMY_WEB_PUBLIC_URL=<Vercel domeni yoki custom domain>
ACADEMY_COOKIE_SECURE=true
APP_ENV=production
```

### Bot

```env
DATABASE_URL=<Aqldor PostgreSQL URL>
TELEGRAM_BOT_TOKEN=<yangi Telegram bot tokeni>
TELEGRAM_ADMIN_IDS=<admin Telegram IDlari>
ACADEMY_API_URL=https://aqldor-api.onrender.com
ACADEMY_BOT_API_KEY=<API bilan aynan bir xil sir>
ACADEMY_WEB_PUBLIC_URL=<Vercel domeni yoki custom domain>
APP_ENV=production
```

`ACADEMY_BOT_API_KEY` API va botda bir xil bo‘lishi shart.

API deploy bo‘lgach tekshiring:

```text
https://aqldor-api.onrender.com/healthz
```

Natija:

```json
{"status":"ok","service":"ziyoacademy"}
```

## 3. Web’ni Vercel’ga joylash

1. Vercel’da **Add New → Project**.
2. GitHub repository’ni tanlang.
3. **Root Directory:** `web`.
4. Framework: **Next.js**.
5. Environment Variables:

```env
API_INTERNAL_URL=https://aqldor-api.onrender.com
```

6. **Deploy** ni bosing.

Vercel bergan domenni API va botdagi `ACADEMY_WEB_PUBLIC_URL` ga qo‘ying va
qayta deploy qiling.

## 4. Telegram botni tekshirish

- `/start` — ro‘yxatdan o‘tish.
- `/akademiya` — Aqldor saytiga kirish.
- Ro‘yxatdan o‘tgan foydalanuvchi 10 daqiqalik, bir martalik havola oladi.
- Saytda alohida parol yoki ro‘yxatdan o‘tish formasi bo‘lmaydi.

## 5. Custom domain

1. Domainni Vercel’ga ulang.
2. DNS’da Vercel ko‘rsatgan yozuvlarni qo‘ying.
3. API va botda `ACADEMY_WEB_PUBLIC_URL` ni yangi HTTPS domenga almashtiring.
4. `ACADEMY_COOKIE_SECURE=true` bo‘lsin.
5. Qayta deploy qiling.

Namuna:

```env
ACADEMY_WEB_PUBLIC_URL=https://academy.example.uz
ACADEMY_COOKIE_SECURE=true
```

## 6. Xavfsizlik

- `.env` hech qachon GitHub’ga yuklanmasin.
- Telegram bot tokeni avval chatga tashlanganligi uchun BotFather’da yangilang.
- Supabase parolini faqat hosting muhit o‘zgaruvchilarida saqlang.
- `anon` va `authenticated` Supabase kalitlarini web’da ishlatmang; Aqldor
  backend o‘z PostgreSQL ulanishi orqali ishlaydi.
- Productionda HTTPS majburiy.

## Muqobil: bitta VPS

Agar barcha xizmatlarni bitta joyda boshqarish kerak bo‘lsa:

1. Ubuntu VPS oling.
2. Docker va Docker Compose o‘rnating.
3. Kodni serverga yuklang.
4. `.env` ni production qiymatlari bilan yarating.
5. `docker compose up --build -d` ni ishga tushiring.
6. Nginx orqali HTTPS va domain ulang.

Bu variant API, bot va web’ni bir xil serverda uslab turadi va Supabase’ni
tashqi PostgreSQL sifatida ishlatadi.
