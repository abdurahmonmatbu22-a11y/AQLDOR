# Aqldor — bepul serverga chiqarish

Eng qulay bepul tuzilma:

- **Render:** bitta Docker xizmatida Next.js sayt, FastAPI API va Telegram bot.
- **Supabase:** tashqi PostgreSQL bazasi.
- **UptimeRobot:** Render bepul xizmatini uxlamaslik uchun 5 daqiqada bir marta ping qiladi.

> Render bepul web xizmati 15 daqiqa hech qanday trafik bo‘lmasa uxlaydi.
> UptimeRobot ulangan bo‘lsa, bitta xizmat oyiga 720–744 soat ishlaydi va
> Render’ning 750 bepul soatlik kvotasiga sig‘adi. Bu 24/7 ishlashni ta’minlaydi,
> ammo Render bepul rejimi production kafolati bermaydi.

## 1. Kodni GitHub’ga qo‘yish

1. GitHub’da `aqldor` nomli repository yarating.
2. `aqldor-deploy.zip` arxivini oching.
3. Ichidagi barcha fayllarni repository’ga yuklang.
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

## 2. Render’da ochish

1. Render’da **New → Blueprint** ni tanlang.
2. GitHub repository’ni tanlang.
3. `render.yaml` avtomatik o‘qiladi va bitta `aqldor` xizmati yaratiladi.
4. Quyidagi maxfiy qiymatlarni kiriting:

```env
DATABASE_URL=<Supabase PostgreSQL URL>
ACADEMY_DATABASE_URL=<Supabase PostgreSQL URL bilan aynan bir xil>
TELEGRAM_BOT_TOKEN=<Telegram bot tokeni>
TELEGRAM_ADMIN_IDS=1328550453
ACADEMY_BOT_API_KEY=<uzun tasodifiy sir>
ACADEMY_WEB_PUBLIC_URL=https://SIZNING-SERVIS.onrender.com
```

`DATABASE_URL` va `ACADEMY_DATABASE_URL` bir xil Supabase URL bo‘lishi mumkin.
Bot va sayt migratsiyalari avtomatik qo‘llanadi. Toza shablon: `.env.aqldor.example`.

Agar token yoki parol chatga tushgan bo‘lsa, uni darhol yangilang:
Telegram tokenini BotFather’da `/revoke` qiling, Supabase parolini reset qiling
va yangi `ACADEMY_BOT_API_KEY` yarating.

`ACADEMY_BOT_API_KEY` ni xavfsiz saqlang. U API va bot orasidagi ichki
ulanishni himoya qiladi.

## 3. Birinchi tekshiruv

Render deploy tugagach oching:

```text
https://SIZNING-SERVIS.onrender.com/
```

API tekshiruvi:

```text
https://SIZNING-SERVIS.onrender.com/api/platform
```

Agar `ACADEMY_WEB_PUBLIC_URL` noto‘g‘ri bo‘lsa, Render’da uni yangilab
**Manual Deploy → Deploy latest commit** qiling.

## 4. Uxlamaslik uchun ping

1. [UptimeRobot](https://uptimerobot.com/) da bepul akkaunt oching.
2. **Add New Monitor → HTTP(s)** ni tanlang.
3. URL: `https://SIZNING-SERVIS.onrender.com/`
4. Interval: **5 minutes**.
5. Monitor’ni saqlang.

Endi Render xizmati har 5 daqiqada trafik oladi va uxlamaydi.

## 5. Telegram botni tekshirish

- `/start` — ro‘yxatdan o‘tish.
- `/akademiya` — saytga shaxsiy havola olish.
- Bot nomi **Aqldor**, username hozircha `@ziyona_bot`.

## 6. Xavfsizlik

- `.env` hech qachon GitHub’ga yuklanmasin.
- Telegram bot tokenini BotFather’da yangilang.
- Supabase parolini faqat Render muhit o‘zgaruvchilarida saqlang.
- Productionda HTTPS majburiy.
- Render bepul rejimi fayllarni doimiy saqlamaydi; barcha muhim ma’lumot
  Supabase’da saqlanadi.

## Muqobil: kuchliroq server

Aqi 24/7 kafolati va ko‘proq resurs kerak bo‘lsa, `render-pro.yaml` yoki
`docker-compose.yml`dan foydalanish mumkin. `render-pro.yaml` API va botni
alohida xizmat qiladi, ammo worker pulli bo‘ladi.
