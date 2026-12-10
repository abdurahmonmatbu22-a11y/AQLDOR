# Aqldor — konsepsiya va 1-bosqich

**Sana:** 2026-12-09  
**Shiori:** Sodda tushuncha, aniq natija, tizimli o‘sish.

## 1. Mahsulot formulasi

**Sifatli bepul asos + chuqurlashtirilgan pullik kurslar + avtomatik CRM.**

O‘quvchi avval bepul mavzularda sifatni ko‘radi, bilim xaritasi bo‘yicha
mustahkamlanadi va tayyor bo‘lgach pullik chuqurlashtirishni sotib oladi.
Har bir faollik, natija va to‘lov CRMda saqlanadi.

## 2. Yakuniy qarorlar

| Masala | Qaror |
|---|---|
| Brend | Aqldor |
| Bot | Mavjud @aqldor_bot |
| Ro‘yxatdan o‘tish | Telegram bot orqali |
| Saytga kirish | Bot yuborgan bir martalik shaxsiy havola |
| Dizayn | Navy–mint, boshqariladigan dizayn tokenlari va admin drawer |
| Dars | Qisqa video/matn → 5 mashq → mastery |
| Pulli kirish | Freemium + kurs + Pro obuna + marafon |
| To‘lov | Keyinchalik Click/Payme/Uzum API; hozir admin tasdiqlash |
| Aqldor | Mavjud funksiyalar saqlanadi; akademiya alohida modul |

## 3. O‘qitish mexanizmi

### Bilim xaritasi

`Fan → Kurs → Mavzu → Dars → 5 mashq → Keyingi bosqich`

- Mashqlar kichik, tushunarli va ketma-ket qiyinlashadi.
- Kamida 4/5 to‘g‘ri javob mastery uchun yetarli.
- 4/5 dan kam bo‘lsa, yangi o‘xshash mashqlar beriladi.
- Hint faqat javobni ochmaydi: birinchi yo‘nalish, keyin qadam-baqadam yechim.
- Xato bo‘yicha mavzu va tushunmovchilik belgisi CRMga yoziladi.

### Progress

- Tugallangan mavzular.
- Ketma-ket o‘qish kunlari.
- Mustahkamlangan ko‘nikmalar.
- Kurs bo‘yicha o‘zlashtirish foizi.
- Keyingi tavsiya etilgan dars.

## 4. Biznes modeli

1. Har kursda bepul boshlang‘ich mavzular.
2. Bitta kursni bir martalik sotib olish.
3. Pro: barcha kurslar, yopiq testlar va ustoz tekshiruvi.
4. Marafon/intensiv: vaqt cheklangan guruh.
5. Avtomatik to‘lov: Click/Payme/Uzum, keyingi bosqichda.
6. Promo-kod, referral va bepul darslarni tugatganlarga chegirma.
7. Admin tasdiqlash vaqtinchalik fallback sifatida ishlaydi.

## 5. CRM

Har bir foydalanuvchi uchun:

- Telegram, telefon va ism.
- Qiziqayotgan fan/kurs.
- Bepul/pullik dars holati va progress.
- Oxirgi faollik.
- To‘lov, obuna va promo-kod.
- Test natijalari va zaif mavzular.
- Eslatma va qayta aloqa tarixi.

Filtrlar: bepul foydalanuvchi, savat/qoldirilgan to‘lov, faol o‘quvchi,
tugallagan o‘quvchi, obuna bo‘lgan, muddati o‘tgan. CSV/Excel eksport.

## 6. Asosiy interfeys

1. **Landing:** 10 sekundda qiymat, bepul sinash, kurslar va ishonch.
2. **Katalog:** fan/daraja, bepul/pullik, darslar soni va narx.
3. **O‘quv xonasi:** mavzular chapda, dars o‘rtada, progress tepada.
4. **Natija:** mastery, hintlar va keyingi qadam.
5. **Kabinet:** kurslar, obuna, to‘lovlar va sozlamalar.
6. **Admin:** kontent, testlar, foydalanuvchilar/CRM, to‘lov va statistika.

## 7. 1-bosqich doirasi

1. Alohida `academy/` moduli va `web/` Next.js loyihasi.
2. FastAPI healthcheck va xavfsiz ichki API.
3. Telegram orqali user yaratish/birlashtirish.
4. 10 daqiqalik, bir martalik web login token.
5. HttpOnly DB-backed web session.
6. Botda `/akademiya` va «Saytga kirish» tugmasi.
7. Landing, katalog va kabinetning birinchi sifatli dizayni.
8. Migratsiya, Docker va avtomatik testlar.

**1-bosqich natijasi:** foydalanuvchi @aqldor_bot orqali Aqldor
kabinetiga xavfsiz kiradi; sayt ishlaydi; Aqldor registratsiyasi buzilmaydi.

## 8. Bosqichlar holati

- [x] Next.js sayt, Telegram login va Supabase bazasi.
- [x] Bilim xaritasi, mashqlar, mastery, hint va progress.
- [x] 4 modullik imtihon, Desmos/offline kalkulyator va natija tahlili.
- [x] Maxsus test engine, server scoring va xodimlar importi.
- [x] Admin/CRM, rollar, bloklash, buyurtmalar, kontent, dizayn va reklama.
- [ ] Kurs/mavzu/dars uchun to‘liq admin CRUD va video darslar.
- [ ] Click/Payme/Uzum, obuna, promo-kod va referral.
- [ ] Eslatmalar, kengaytirilgan analitika va Excel eksport.
- [ ] Production domen, monitoring va launch hardening.

## 9. Joriy holat

**Bajarildi:** Aqldor logotipli navy–mint sayt, 6 kurs yo‘nalishi, SAT Math,
Vocabulary, 4 modullik imtihon, maxsus testlar, DOCX/PDF import, kutubxona,
Telegram login, mastery/progress, buyurtmalar, admin/CRM, xodimlar ofisi,
dizayn/reklama boshqaruvi, Supabase `004_platform` migratsiyasi va 67 ta
umumiy test.

Sayt Arena preview’da ishlaydi. Tashqi Telegram havolasi uchun haqiqiy domen
kerak. Batafsil natija: `AQLDOR.md`.

## 10. Sifat mezozlari

- Har bir o‘quvchi amali serverda va bazada tasdiqlanadi.
- Token, session va to‘lovlar xavfsiz saqlanadi.
- Mobil va desktopda dizayn tekshiriladi.
- Har bir yangi funksiya uchun test yoziladi.
- Ishlayotgan Aqldor botiga regressiya testlar qo‘llanadi.
- Tayyor bo‘lmagan funksiya "ishlaydi" deb belgilanmaydi.
