import type { Metadata } from 'next';
import Link from 'next/link';
import { Header } from '@/components/Header';
import { Footer } from '@/components/Footer';
import { courses, lessons, vocabulary } from '@/lib/content';
import { getPlatform } from '@/lib/platform';

export const dynamic = 'force-dynamic';
export const metadata: Metadata = { title: 'SAT bo‘limi', description: 'SAT Math, Vocabulary va Real Test Exam — bitta tizimda.' };

export default async function SatPage() {
  const platform = await getPlatform();
  const mathCourse = courses.find((course) => course.slug === 'sat-math');
  const mathLessons = lessons.filter((lesson) => lesson.courseSlug === 'sat-math');
  const tests = platform?.tests.filter((test) => ['SAT Math', 'SAT Vocabulary', 'Real Test Exam'].includes(test.section)) || [];
  return (
    <>
      <Header />
      <main>
        <section className="sat-hero">
          <div className="container sat-hero__grid">
            <div><span className="tag t-purple">🎓 SAT MARKAZI</span><h1>SAT ga<br /><span>tizimli tayyorlaning.</span></h1><p>Math nazariyasi, vocabulary va 4 modulli imtihon. Har bir qadamda mastery va aniq natija.</p><div className="welcome-actions"><Link className="btn btn-purple" href="/dars/algebra">SAT Math ni boshlash →</Link><Link className="btn btn-out" href="/imtihon">Imtihonni ochish</Link></div></div>
            <div className="sat-hero__stats"><article><b>6</b><span>Math mavzu</span></article><article><b>{vocabulary.length}</b><span>asosiy so‘z</span></article><article><b>4</b><span>imtihon moduli</span></article><article><b>1600</b><span>ball shkalasi</span></article></div>
          </div>
        </section>

        <section className="section"><div className="container">
          <div className="hub-section-title"><div><span className="eyebrow">SAT MATH</span><h2>Nazariya, formula va mashq.</h2><p>{mathCourse?.description}</p></div><Link className="text-link" href="/kurslar/sat-math">To‘liq kurs →</Link></div>
          <div className="sat-topic-grid">{mathLessons.map((lesson, index) => <Link href={`/dars/${lesson.slug}`} className="sat-topic-card" key={lesson.slug}><div><span className="sat-topic-card__number">{String(index + 1).padStart(2, '0')}</span><span className="tag t-mint">{lesson.quiz.length} mashq</span></div><h3>{lesson.emoji} {lesson.title}</h3><p>{lesson.theory}</p><div className="sat-topic-card__meta"><span>{lesson.formulas.length} formula</span><span>{lesson.glossary.length} lug‘at atamasi</span><b>O‘rganish →</b></div></Link>)}</div>
        </div></section>

        <section className="section section--tint"><div className="container sat-feature-grid">
          <article className="sat-feature-card"><span className="sat-feature-card__icon">🇬🇧</span><span className="tag t-mint">VOCABULARY</span><h2>So‘z boyligingizni kuchaytiring.</h2><p>Kartochkalar, talaffuz, qidiruv va tezkor test bilan so‘zlarni takrorlang.</p><Link className="btn btn-navy" href="/vocabulary">Lug‘atga kirish →</Link></article>
          <article className="sat-feature-card sat-feature-card--purple"><span className="sat-feature-card__icon">⏱</span><span className="tag t-purple">REAL TEST EXAM</span><h2>Haqiqiy vaqt rejimida sinov.</h2><p>RW 32 + 32 daqiqa, Math 35 + 35 daqiqa. Desmos va offline kalkulyator.</p><Link className="btn btn-purple" href="/imtihon">Imtihonni boshlash →</Link></article>
        </div></section>

        <section className="section"><div className="container">
          <div className="hub-section-title"><div><span className="eyebrow">QO‘SHIMCHA TESTLAR</span><h2>O‘qituvchilar tomonidan yuklangan testlar.</h2><p>Modullar va vaqt chegaralari bilan server tomonda tekshiriladi.</p></div></div>
          {tests.length ? <div className="course-grid">{tests.map((test) => <article className="panel custom-test-card" key={test.id}><span className="tag t-purple">{test.section}</span><h3>{test.name}</h3><p>{test.total_questions} savol · {test.total_minutes} daqiqa · {test.modules.length} modul</p><Link className="button button--dark button--small" href={`/test/${test.id}`}>Testni boshlash →</Link></article>)}</div> : <div className="empty-state"><h3>Hozircha qo‘shimcha test yo‘q</h3><p>Yangi testlar o‘qituvchilar tomonidan qo‘shiladi va admin tasdiqlaydi.</p></div>}
        </div></section>
      </main>
      <Footer />
    </>
  );
}
