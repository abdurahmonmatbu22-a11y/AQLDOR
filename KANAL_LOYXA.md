# Online o‘quv platformasi — tuzilish rejasi

**Sana:** 2026-12-09  
**Holati:** 1-qadam — loyiha tuzilishi va texnik arxitektura. Hali kod yozilmaydi.

## 1. Qabul qilingan qarorlar

| Masala | Qaror |
|---|---|
| Platforma | Telegram kanal + Telegram bot + web sayt |
| Dars formati | Video + matn + test |
| To‘lov | Boshlang‘ida qo‘lda: foydalanuvchi chek yuboradi, admin tasdiqlaydi |
| Auditoriya | Umumiy: barcha yo‘nalishlar, kurslar keyin qo‘shiladi |
| Aqldor bilan aloqa | Umumiy texnologiya va tajriba ishlatiladi, lekin ma’lumotlar alohida saqlanadi |
| Saytga kirish | Faqat Telegram bot orqali ro‘yxatdan o‘tish; bot shaxsiy kirish havolasini yuboradi |
| Alohida web parol | Birinchi versiyada yo‘q; Telegram hisobi asosiy identifikator |

### Nima uchun shu tuzilma?

- **Telegram kanal:** yangiliklar, bepul darslar va yangi kurslar e’loni.
- **Telegram bot:** ro‘yxatdan o‘tish, shaxsiy kabinetga kirish, test natijalari va eslatmalar.
- **Web sayt:** darslarni ko‘rish, test topshirish, to‘lov chekini yuborish va progress.
- **Admin panel:** kurs/dars/test boshqaruvi, to‘lovlarni tasdiqlash va statistika.

Kanal o‘zi test platformasi emas. U foydalanuvchini bot va saytga olib kiradigan
marketing/kirish nuqtasi bo‘ladi. Shunda testlar, pullik kontent va to‘lovlar
xavfsiz va qulay tarzda boshqariladi.

---

## 2. Katta tuzilma

```text
                     TELEGRAM
        ┌──────────────┴──────────────┐
        │                             │
   KANAL (broadcast)             BOT (shaxsiy)
   • bepul dars havolasi         • /start
   • kurs e’lonlari              • ro‘yxatdan o‘tish
   • eslatmalar                  • test natijasi
        │                             │
        └──────────┬──────────────────┘
                   │
              WEB SAYT
        ┌──────────┼───────────────┐
        │          │               │
    Landing     O‘quvchi          Admin
    Kurslar     kabinet           panel
    Bepul dars  • darslar          • kontent
    Narxlar     • testlar          • to‘lovlar
    Kirish      • progress         • foydalanuvchilar
               • chek yuborish     • statistika
                   │
                   │
              FASTAPI BACKEND
     Auth | Courses | Lessons | Tests | Payments
                   │
          POSTGRESQL + FILE STORAGE
       foydalanuvchi | kontent | natija | chek
```

### Tavsiya etiladigan texnologiyalar

- **Frontend:** Next.js 14 App Router, TypeScript.
- **Backend:** FastAPI, Python 3.12+.
- **Bot:** aiogram 3.x, long polling yoki webhook.
- **Baza:** PostgreSQL, SQLAlchemy 2.0 async.
- **Video:** S3-mos object storage yoki VPS disk; keyinchalik Cloudflare Stream/R2.
- **To‘lov:** birinchi versiyada qo‘lda tasdiqlash; chek fayli xavfsiz saqlanadi.
- **Deploy:** Docker Compose, keyinchalik VPS + Nginx + HTTPS.
- **Monitoring:** healthcheck, log, backup va xato ogohlantirishlari.

> Aqldor uchun yozilgan auth, test va bot tajribasi qayta ishlatiladi.
> Ammo platformalarning bazasi va rollari alohida bo‘lishi maqsadga mos.

---

## 3. Asosiy modullar

### 3.1. Hisoblar va rollar

| Rol | Imkoniyatlar |
|---|---|
| `student` | Bepul/pullik darslar, testlar, o‘z natijalari, chek yuborish |
| `admin` | Kontent yaratish, test kaliti, to‘lovni tasdiqlash, foydalanuvchilarga yordam |
| `superadmin` | Adminlar, narxlar, tizim sozlamalari va to‘liq audit |

**Ro‘yxatdan o‘tish faqat Telegram botda bo‘ladi.** Saytda alohida forma,
parol yoki ro‘yxatdan o‘tish sahifasi kerak emas. Bot foydalanuvchini
ro‘yxatdan o‘tkazgach, unga shaxsiy web sayt havolasini yuboradi.
Telefon raqam hisobni birlashtirish va admin to‘lovlarni tekshirish uchun
ishlatiladi. Bot va web aynan bir foydalanuvchi hisobidan foydalanadi.

### Telegram orqali saytga kirish oqimi

1. Foydalanuvchi botga `/start` yuboradi.
2. Bot ism va telefon raqamini tekshiradi.
3. Hisob yaratiladi yoki oldingi hisob topiladi.
4. Bot **noyob, vaqtinchalik va bir martalik** kirish havolasini yaratadi.
5. Foydalanuvchi havolani bosib saytda shaxsiy kabinetiga kiradi.
6. Server havolani tekshiradi, xavfsiz session yaratadi va havolani ishlatilgan
   deb belgilaydi.
7. Keyingi kirishlar uchun botdagi **«Saytga kirish»** tugmasi yangi havola
   beradi. Eski havola qayta ishlatilmaydi.

### Kirish havolasi xavfsizligi

- Havolada taxmin qilib bo‘lmaydigan kuchli token bo‘ladi.
- Token faqat qisqa vaqt, masalan **10 daqiqa** amal qiladi.
- Token faqat **bir marta** ishlatiladi.
- Token aynan shu Telegram foydalanuvchiga bog‘lanadi.
- Token log fayllariga, analytics’ga yoki admin xabarlariga yozilmaydi.
- Ishlatilgan yoki muddati o‘tgan havola rad etiladi.
- Kirish muvaffaqiyatli bo‘lgach, brauzerda xavfsiz session cookie beriladi.
- Bot va sayt alohida tokenlardan foydalanadi; ular bir-biriga aralashtirilmaydi.

**Muhim:** oddiy sayt manzili (`https://sayt.uz`) hammaga bir xil bo‘ladi.
Shaxsiy kirish havolasi esa `/auth/telegram?token=...` ko‘rinishida bo‘ladi.
Haqiqiy token havola yaratilganda faqat Telegram xabarida ko‘rsatiladi.

### 3.2. Kurslar

Har kursda:

- nom, tavsif, muqova, narx va valyuta;
- bepul/pullik holati;
- darslar ro‘yxati;
- kursga kim kirgani;
- progress va tugallanganlik foizi;
- kurs bo‘yicha testlar.

### 3.3. Darslar

Har darsda:

- video yoki video havolasi;
- matnli izoh va resurslar;
- “tushunarli bo‘ldi” belgisi;
- darsdan keyin test yoki amaliy vazifa;
- oldingi/keyingi dars navigatsiyasi.

Bepul darsni hammaviqat ko‘radi. Pullik dars faqat kursga kirganlarga ko‘rinadi.

### 3.4. Testlar

- Savol banki va mavzu bo‘yicha savollar.
- Variant A/B/C/D, bitta yoki bir nechta to‘g‘ri javob.
- Taymer, savollar aralashishi va savollar soni sozlanadi.
- Harakatni server saqlaydi; refresh/internet uzilganda davom etadi.
- Topshirgach ball, foiz va mavzu bo‘yicha xatolar ko‘rsatiladi.
- Admin har test uchun urinish soni va vaqtni belgilaydi.
- Natijalar keyinchalik reyting va sertifikat uchun ishlatiladi.

### 3.5. To‘lov va kirish huquqi

**Birinchi versiya — qo‘lda tasdiqlash:**

1. Foydalanuvchi pullik kursni tanlaydi.
2. Kurs narxi va to‘lov ma’lumotlari chiqadi.
3. Click/Payme/karta orqali to‘lov qiladi.
4. Chek skrinshoti yoki to‘lov ID’sini yuboradi.
5. Admin panelda “kutilayotgan to‘lov” paydo bo‘ladi.
6. Admin to‘lovni tekshiradi va tasdiqlaydi yoki rad etadi.
7. Tasdiqlanganda kursga kirish avtomatik ochiladi.
8. Foydalanuvchi Telegram bot va sayt orqali xabar oladi.

Muhim: **to‘lov yuborildi degani kurs ochilgan degani emas.** Faqat admin
tasdiqlagach kirish huquqi beriladi. Har bir amal audit logga yoziladi.

Keyingi versiyada Click/Payme merchant API va avtomatik obuna qo‘shilishi mumkin.

### 3.6. Bildirishnomalar

- To‘lov qabul qilindi/rad etildi.
- Yangi dars yoki test e’loni.
- Test vaqti tugayotgani.
- Kurs progressi.
- Kanalda yangi bepul material.

Barcha bildirishnomalar sozlamalarda o‘chirilishi mumkin.

---

## 4. Web sayt sahifalari

### Ommaviy sahifalar

| Sahifa | Vazifasi |
|---|---|
| `/` | Landing: platforma qanday ishlaydi, kurslar, afzalliklar |
| `/courses` | Kurslar katalogi, narx va filtrlar |
| `/courses/[slug]` | Kurs haqida, dastur, narx, kirish tugmasi |
| `/learn/[slug]` | Kurs ichidagi darslar ro‘yxati |
| `/lessons/[slug]` | Bepul yoki ruxsatli dars |
| `/auth/telegram` | Bot yuborgan bir martalik havolani tekshirib session yaratadi |
| `/kabinet` | Telegram orqali avtorizatsiya qilingan foydalanuvchi kabineti |
| `/pricing` | Kurs narxlari va to‘lov jarayoni |

### O‘quvchi kabineti

| Sahifa | Vazifasi |
|---|---|
| `/dashboard` | Mening kurslarim, progress, davom etish tugmasi |
| `/my-tests` | Testlar, natijalar va qayta urinish imkoniyati |
| `/payments` | To‘lovlar tarixi va chek yuborish |
| `/profile` | Ism, telefon va bildirishnoma sozlamalari |

### Test oynasi

- Alohida focus rejimi: `/tests/[id]/attempt`.
- Server taymeri va qolgan vaqt.
- Savollar orasida navigatsiya va belgilangan savollar.
- Avtomatik draft saqlash.
- Vaqt tugaganda avtomatik topshirish.
- Natija diagrammasi va mavzu bo‘yicha tavsiyalar.

### Admin panel

| Bo‘lim | Imkoniyatlar |
|---|---|
| Dashboard | Foydalanuvchilar, sotuvlar, test natijalari, conversion |
| Kurslar/darslar | CRUD, tartib, bepul/pullik, video yuklash |
| Testlar | Savollar, kalitlar, vaqt, urinishlar |
| Foydalanuvchilar | Rol, bloklash, kurs tarixi, progress |
| To‘lovlar | Chekni ko‘rish, tasdiqlash/rad etish |
| Habarlar | Telegram kanal/botga e’lon va eslatma |
| Audit | Admin amallari, kim/qachon/nima o‘zgardi |

---

## 5. Telegram qismi

### Kanal

- Kurs va bepul dars e’lonlari.
- Web saytga havolalar.
- Qisqa video/matn materiallari.
- To‘lov va ro‘yxatdan o‘tish jarayoni haqida qo‘llanma.

Kanalga pullik darsning to‘liq mazmuni yoki test javoblari qo‘yilmaydi.

### Bot buyruqlari

- `/start` — ro‘yxatdan o‘tish yoki kabinetga o‘tish.
- Ro‘yxatdan o‘tgach yoki har `/start` da **«🌐 Saytga kirish»** tugmasi va
  shaxsiy havola yuboriladi.
- `/courses` — kurslar va havolalar.
- `/mytests` — natijalar.
- `/pay` — to‘lov uchun ko‘rsatma.
- `/help` — yordam.
- `/admin` — faqat admin uchun.

Bot testni to‘liq bajarishga ruxsat berishi ham mumkin, ammo birinchi versiyada
asosiy o‘quv jarayoni web saytda bo‘lishi tavsiya etiladi. Bot natija, eslatma
va tezkor kirish uchun ishlatiladi.

---

## 6. Ma’lumotlar bazasi tuzilishi

| Jadval | Asosiy ma’lumot |
|---|---|
| `users` | ism, telegram_id, telefon, rol, holat |
| `user_identities` | Telegram account va web session bilan birlashtirish |
| `web_login_tokens` | bir martalik Telegram kirish tokeni, muddat va ishlatilgan vaqti |
| `courses` | kurs, narx, tavsif, holat |
| `course_enrollments` | kim, qaysi kursga, qachon kirgan |
| `lessons` | video, matn, bepul/pullik, tartib |
| `lesson_progress` | ko‘rilgan, tugallangan, vaqt |
| `test_sets` | test sozlamalari va kurs/dars bilan aloqasi |
| `questions` | savol, variantlar, kalit, izoh |
| `test_attempts` | boshlanish, tugash, holat, draft |
| `submissions` | javoblar, ball, foiz, natija |
| `payments` | kurs, summa, chek, holat, admin |
| `payment_events` | yaratildi/tasdiqlandi/rad etildi audit |
| `notifications` | yuborilishi kerak bo‘lgan xabarlar |
| `audit_logs` | admin harakatlari |
| `auth_tokens`, `web_login_tokens` | Telegram orqali bir martalik web kirish va session |

### Asosiy bog‘lanish

```text
users ──< course_enrollments >── courses
users ──< lesson_progress >── lessons
courses ──< lessons
lessons/test_sets ──< questions
users ──< test_attempts >── test_sets
test_attempts ──1 submissions
users ──< payments >── courses
payments ──< payment_events
```

Barcha pullik kontentga kirish serverda tekshiriladi. Frontend’da tugmani
yashirish xavfsizlik emas.

---

## 7. Muhim texnik qoidalar

1. **Server-authoritative test:** taymer, kalit va natija faqat backendda.
2. **Bitta faol attempt:** refresh va qayta kirishda natija yo‘qolmaydi.
3. **Tranzaksiyalar:** to‘lov tasdiqlash va kursga kirish birgalikda saqlanadi.
4. **Chek xavfsizligi:** fayl turi/hajmi tekshiriladi, chekni faqat admin ko‘radi.
5. **Audit:** narx, rol va to‘lov o‘zgarishlari qaytarib bo‘lmaydigan logda.
6. **Rate limit:** login, OTP, test yuborish va chek yuklash uchun.
7. **Backup:** PostgreSQL va kontent fayllari muntazam zaxiralanadi.
8. **Privacy:** telefon va to‘lov ma’lumotlari boshqa o‘quvchilarga ko‘rinmaydi.
9. **HTTPS:** production’da majburiy.
10. **Monitoring:** bot/web/DB healthcheck va xato alertlari.

---

## 8. Bosqichma-bosqich ishlab chiqish

### 1-bosqich: poydevor va tuzilma

- Kelishilgan arxitektura va ekranlar sxemasi.
- Alohida loyiha repository.
- Docker, PostgreSQL, FastAPI, Next.js va bot skeleti.
- Rollar, user modeli va asosiy migratsiyalar.
- Admin, student va test uchun umumiy qoidalar.

**Natija:** bo‘sh, lekin ishga tayyor fundamentalar.

### 2-bosqich: kanal, bot va ro‘yxatdan o‘tish

- Telegram kanal va bot yaratish ko‘rsatmalari.
- `/start`, ro‘yxatdan o‘tish va web’ga xavfsiz havola.
- Telegram orqali shaxsiy web login va profil.
- Saytda alohida ro‘yxatdan o‘tish yo‘q: bot tasdiqlagan foydalanuvchi
  bir martalik havola orqali kiradi.
- Kanal uchun birinchi e’lon va bepul dars havolasi.

**Natija:** foydalanuvchi kanaldan botga, botdan saytga o‘tadi.

### 3-bosqich: kurs va darslar

- Admin panelda kurs/dars yaratish.
- Video yuklash yoki havola qo‘shish.
- Bepul/pullik dars ko‘rish.
- Progress saqlash.

**Natija:** bir kurs va bir nechta dars real o‘quvchi tomonidan ko‘riladi.

### 4-bosqich: test tizimi

- Savol banki va test yaratish.
- Test oynasi, server taymeri va draft.
- Tekshirish, natija va izohlar.
- Telegram’da natija xabari.

**Natija:** o‘quvchi darsni ko‘rib, test topshiradi va natijani oladi.

### 5-bosqich: pullik kurs va to‘lov

- Narx va kursga kirish ekranlari.
- Chek yuborish.
- Admin tasdiqlash/rad etish.
- To‘lov tarixi va audit.

**Natija:** to‘lov qilingandan keyin kurs avtomatik ochiladi.

### 6-bosqich: eslatmalar va statistika

- Kanal/bot e’lonlari.
- To‘lov, progress va test statistikasi.
- CSV eksport va kunlik hisobot.

**Natija:** admin butun jarayonni boshqaradi.

### 7-bosq: barqarorlik va launch

- To‘liq testlar, load test va xavfsizlik tekshiruvi.
- Backup/restore sinovi.
- Domen, HTTPS, Nginx/systemd.
- Foydalanuvchilar bilan yopiq sinov.

**Natija:** real o‘quvchilar uchun ishga tushirish.

---

## 9. Birinchi ish qismi uchun tavsiya

Dastlab quyidagilarni yaratamiz:

1. Alohida loyiha fundamentalari va Docker muhiti.
2. Oddiy landing: kurslar va bepul dars.
3. Telegram bot `/start` va web login.
4. Bitta admin va bitta o‘quvchi roli.
5. Bitta kurs, bitta bepul dars va bitta pullik dars namunasi.
6. Keyin shu ustiga test va to‘lov qo‘shiladi.

Shunday qilib har bir bosqichda ishlaydigan, tekshirilgan natija bo‘ladi.

## 10. Keyingi qadamda kelishiladigan savollar

Quyidagi ma’lumotlar 2-bosqichga o‘tganda kerak bo‘ladi:

- Platforma va Telegram kanal/bot nomlari.
- Logo va asosiy ranglar.
- Birinchi kurs yo‘nalishi va mavzulari.
- Video qayerda saqlanishi (YouTube unlisted, VPS yoki cloud).
- To‘lov ma’lumotlari: karta egasi, Click/Payme hisobi.
- Admin Telegram ID’si va telefon raqami.
- Domen va hosting bormi.

**Hozirgi qaror:** avval shu tuzilishni tasdiqlaymiz. Tasdiqlangach,
1-bosqichning aniq fayllar ro‘yxati va skelet kodini yaratishni boshlaymiz.
