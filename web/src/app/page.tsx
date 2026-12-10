import Link from 'next/link';
import { Header } from '@/components/Header';
import { Footer } from '@/components/Footer';
import { Logo } from '@/components/Logo';
import { CourseCard } from '@/components/CourseCard';
import { MasteryDemo } from '@/components/MasteryDemo';
import { HomeAd } from '@/components/HomeAd';
import { courses, subjects } from '@/lib/content';

const steps = [
  { n: '01', title: 'Fan va mavzuni tanlang', text: 'Matematika, SAT, ingliz yoki rus tili — bilim xaritasi bo‘yicha boshlang.' },
  { n: '02', title: 'Qisqa darsni tushuning', text: 'Nazariya, formula va misol bir joyda. Video darslar ham qo‘shilib boradi.' },
  { n: '03', title: 'Mashq va hint bilan mustahkamlang', text: '5 ta mashq. Hint javobni ochmaydi, faqat to‘g‘ri yo‘nalishni ko‘rsatadi.' },
  { n: '04', title: 'Natijangizni ko‘ring', text: '4/5 mastery, progress va streak kabinetingizda saqlanadi.' },
];

export default function HomePage() {
  return (
    <>
      <Header />
      <main>
        <section className="welcome-section">
          <div className="container">
            <div className="welcome-card">
              <div className="welcome-left">
                <div className="w-grid-pattern" />
                <div className="welcome-left-overlay">
                  <div className="w-seal"><Logo /></div>
                  <h2>AQLDOR</h2>
                  <p>Bilim, intizom va yuqori natija sari yagona zamonaviy ta’lim platformasi.</p>
                  <div className="w-chips"><span className="w-chip">Matematika</span><span className="w-chip">Ingliz tili</span><span className="w-chip">Rus tili</span><span className="w-chip">SAT</span></div>
                </div>
              </div>
              <div className="welcome-right">
                <span className="tag t-mint">◆ AQLDOR TA’LIM PLATFORMASI</span>
                <h1>Xush <span>kelibsiz!</span></h1>
                <p className="welcome-desc">Sifatli bepul darslar, tizimli mashqlar va shaxsiy kabinet — barchasi bir joyda. O‘zingizga mos fanni tanlang va bugunoq boshlang.</p>
                <ul className="welcome-points">
                  <li><span className="w-dot" /> SAT Math, Vocabulary va Real Test Exam</li>
                  <li><span className="w-dot" /> Qisqa nazariya, hint va 5 talik interaktiv mashq</li>
                  <li><span className="w-dot" /> Progress, mastery va streak kabineti</li>
                </ul>
                <div className="welcome-actions">
                  <a className="btn btn-mint" href="https://t.me/ziyona_bot" target="_blank" rel="noreferrer">Telegram orqali bepul boshlash ↗</a>
                  <Link className="btn btn-navy" href="/kurslar">Kurslarni ko‘rish</Link>
                </div>
                <div className="welcome-contact"><span>👤 Ismoilov Abdurahmon</span><span>📞 +998 77 156 78 05</span><span>✈ Aqldor bot</span></div>
              </div>
            </div>
          </div>
        </section>

        <HomeAd />

        <section className="section hub-section" id="bepul">
          <div className="container">
            <div className="hub-section-title"><div><span className="eyebrow">FANLAR MARKAZI</span><h2>Asosiy fanlar va yo‘nalishlar</h2><p>Kerakli bo‘limni tanlab mavzularni o‘rganing yoki test ishlang.</p></div><Link className="text-link" href="/kurslar">Barcha kurslar →</Link></div>
            <div className="subjects-grid">
              {subjects.map((subject) => (
                <Link href={subject.slug === 'sat' ? '/sat' : subject.slug === 'library' ? '/kutubxona' : `/fan/${subject.slug}`} className="sec-card" key={subject.slug} style={{ '--card-accent': subject.color === 'purple' ? '#7c3aed' : subject.color === 'blue' ? '#2563eb' : subject.color === 'peach' ? '#d97706' : '#159a58', '--card-soft': subject.color === 'purple' ? '#f3eeff' : subject.color === 'blue' ? '#eff6ff' : subject.color === 'peach' ? '#fef6e7' : '#eafbf2' } as React.CSSProperties}>
                  <div><div className="sec-ico">{subject.emoji}</div><h3>{subject.title}</h3><p>{subject.description}</p></div>
                  <span className="sec-card__link">Bo‘limga kirish →</span>
                </Link>
              ))}
            </div>
            <Link href="/malumot" className="info-hub-card"><div><span className="tag t-mint">MA’LUMOTLAR MARKAZI</span><h3>Aqldor haqida va boshqaruv</h3><p>Rahbariyat, aloqa, platforma qoidalari va yordam.</p></div><span className="btn btn-mint">Ma’lumotlar bo‘limiga kirish →</span></Link>
          </div>
        </section>

        <section className="section section--tint">
          <div className="container">
            <div className="section-heading"><div><span className="eyebrow">QANDAY ISHLAYDI</span><h2>Faqat video emas.<br />Haqiqiy tushunish.</h2></div><p>Har bir qadam maqsadli: tushuntsiz joy qolmasin va o‘quvchi keyingi mavzuga tayyor bo‘lib o‘tsin.</p></div>
            <div className="steps-grid">{steps.map((step) => <article className="step-card" key={step.n}><span>{step.n}</span><h3>{step.title}</h3><p>{step.text}</p></article>)}</div>
          </div>
        </section>

        <section className="section">
          <div className="container">
            <div className="section-heading"><div><span className="eyebrow">TAVSIYA ETILADI</span><h2>Bugundan boshlash uchun.</h2></div><Link className="text-link" href="/kurslar">Barcha kurslar →</Link></div>
            <div className="course-grid">{courses.filter((course) => course.featured).slice(0, 3).map((course) => <CourseCard key={course.slug} course={course} />)}</div>
          </div>
        </section>

        <section className="section demo-section">
          <div className="container demo-section__grid">
            <div><span className="eyebrow">INTERAKTIV NAMUNA</span><h2>Bitta mavzuni<br />hoziroq sinab ko‘ring.</h2><p>Bu yerda hint ham, mastery ham bor. Saytga kirganingizda natijangiz kabinetga saqlanadi.</p><Link className="button button--dark" href="/dars/algebra">To‘liq darsni ochish →</Link></div>
            <MasteryDemo />
          </div>
        </section>

        <section className="section"><div className="container"><div className="cta-panel"><div><span className="eyebrow">BUGUN BIR QADAM</span><h2>Kelajakdagi o‘zingizga<br />sodda sovg‘a: bilim.</h2><p>Aqldor bot orqali ro‘yxatdan o‘ting va shaxsiy kabinetingizga kiring.</p></div><div className="cta-panel__action"><a className="button button--light" href="https://t.me/ziyona_bot" target="_blank" rel="noreferrer">Aqldor botiga o‘tish ↗</a><small>Bepul boshlang‘ich mavzular bilan</small></div></div></div></section>
      </main>
      <Footer />
    </>
  );
}
