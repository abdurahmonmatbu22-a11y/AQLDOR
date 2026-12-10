# Aqldor saytini ishlatish qo‘llanmasi

## 1. Saytga kirish

1. Telegram’da **Aqldor** botini oching.
2. Birinchi marta ishlatilsa, `/start` buyrug‘ini yuboring va ism, telefon,
   sinf hamda tasdiqlash qadamlarini bajaring.
3. Keyin `/akademiya` buyrug‘ini yuboring.
4. Bot 10 daqiqa amal qiladigan, bir martalik shaxsiy havola yuboradi.
5. Havolani oching. Saytda alohida parol kerak emas.

Botning ko‘rinadigan nomi **Aqldor**. Hozircha Telegram username’i
`@ziyona_bot` bo‘lib qolgan, chunki username’ni faqat BotFather orqali
o‘zgartirish mumkin. Saytdagi barcha tugmalar shu mavjud botga olib boradi.

## 2. O‘quvchi uchun

- **Bosh sahifa:** kerakli fan yoki SAT bo‘limini tanlang.
- **Kurs va dars:** nazariya, formula va misolni o‘qing, 5 ta mashqni bajaring.
- **Hint:** javobni ochmaydi, faqat to‘g‘ri yo‘nalishni ko‘rsatadi.
- **Mastery:** kamida 4/5 to‘g‘ri javob bo‘lsa, mavzu o‘zlashtirilgan deb
  belgilanadi.
- **SAT:** SAT Math, Vocabulary va Real Test Exam bo‘limlari mavjud.
- **Imtihon:** taymer, savol navigatsiyasi, to‘liq ekran va kalkulyatorni
  ishlatish mumkin.
- **Kalkulyator:** Desmos Graphing/Scientific yoki internet bo‘lmasa offline
  rejimdan foydalaning.
- **Kabinet:** progress, streak, mastery, bilim xaritasi, natijalar va
  buyurtmalaringizni ko‘ring.

Real Test Exam natijasi 1600 ballgacha, SAT Math/Vocabulary esa 800 ballgacha
ichki taxminiy ball beradi. Bu rasmiy College Board natijasi emas.

## 3. Kutubxona va buyurtma

1. **Kutubxona** bo‘limiga kiring.
2. Kerakli kitob yoki qo‘llanmani tanlang.
3. **Buyurtma berish** tugmasini bosing.
4. Buyurtma `pending` holatida saqlanadi.
5. Admin buyurtmani tasdiqlagach, to‘lov va yetkazib berish bo‘yicha bog‘lanadi.

Hozircha onlayn to‘lov API ulanmagan, shuning uchun to‘lov admin bilan
kelishiladi.

## 4. O‘qituvchi uchun

O‘qituvchi huquqi admin tomonidan berilishi kerak.

1. `/ofis` sahifasiga kiring.
2. Test nomi va fan/bo‘limni tanlang.
3. Modullar soni va har bir modul vaqtini kiriting.
4. Test matnini qo‘lda joylang yoki TXT, MD, DOCX, PDF, JSON fayl yuklang.
5. To‘g‘ri javob oldiga `+` belgisini qo‘ying. Masalan:

```text
1. 2 + 2 nechaga teng?
A) 3
+B) 4
C) 5
D) 6
```

6. **Tahlil qilish va oldindan ko‘rish** tugmasini bosing.
7. Xatolar bo‘lmasa, **Admin tasdig‘iga yuborish** ni bosing.
8. Admin tasdiqlagach test saytda ko‘rinadi.

## 5. Admin va superadmin uchun

`/admin` sahifasida quyidagilar boshqariladi:

- **Umumiy holat:** foydalanuvchilar, testlar, buyurtmalar va statistika.
- **Foydalanuvchilar:** qidiruv, rol berish, `teacher`/`admin` huquqi va blok.
- **Buyurtmalar:** `pending`, `confirmed`, `rejected`, `cancelled` holatlari.
- **Kontent:** qo‘shimcha fan va kitob qo‘shish/o‘chirish.
- **Testlar:** teacher testlarini tasdiqlash, rad etish yoki yashirish.
- **Dizayn va reklama:** preset, ranglar, shrift, fon, dizayn JSON import/eksport,
  reklama matni, rasm/video yuklash.
- **Amallar jurnali:** admin amallari tarixi.

Admin o‘z admin huquqini olib tashlay olmaydi va bloklay olmaydi.

## 6. Muammo bo‘lsa

- Havola eskirgan bo‘lsa, botda qayta `/akademiya` yuboring.
- Kirish bo‘lmasa, brauzerdagi eski cookie’ni tozalang yoki boshqa brauzerda
  sinang.
- Test importida xato bo‘lsa, `+` belgisi va variant harflarini tekshiring.
- PDF skannerlangan bo‘lsa, matnni nusxalab maydonga joylang.
- Buyurtma yoki huquq masalasi uchun admin bilan bog‘laning.
