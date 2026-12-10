import type { Metadata } from 'next';
import Link from 'next/link';
import { notFound } from 'next/navigation';
import { Header } from '@/components/Header';
import { Footer } from '@/components/Footer';
import { LessonPlayer } from '@/components/LessonPlayer';
import { getCourse, getPublicLesson, getLesson } from '@/lib/content';

type Props = { params: { slug: string } };

export function generateStaticParams() {
  return ['algebra', 'foiz', 'chiziqli', 'darajalar', 'geometriya', 'ehtimol', 'english-basics', 'russian-basics'].map((slug) => ({ slug }));
}

export function generateMetadata({ params }: Props): Metadata {
  const lesson = getLesson(params.slug);
  return { title: lesson?.title || 'Dars', description: lesson?.theory.slice(0, 150) };
}

export default function LessonPage({ params }: Props) {
  const lesson = getPublicLesson(params.slug);
  if (!lesson) notFound();
  const course = getCourse(lesson.courseSlug);
  const courseLessons = course?.lessons || [];
  const currentIndex = courseLessons.indexOf(lesson.slug);
  const nextSlug = courseLessons[currentIndex + 1];
  const nextLesson = nextSlug ? getLesson(nextSlug) : null;

  return (
    <>
      <Header />
      <main className="lesson-page">
        <div className="container">
          <div className="lesson-breadcrumb"><Link href="/kurslar">Kurslar</Link><span>/</span><Link href={`/kurslar/${lesson.courseSlug}`}>{course?.title}</Link><span>/</span><b>{lesson.title}</b></div>
          <div className="lesson-layout">
            <article className="lesson-content">
              <div className="lesson-heading"><span className="lesson-emoji">{lesson.emoji}</span><div><span className="eyebrow">QISQA DARS</span><h1>{lesson.title}</h1></div></div>
              <div className="video-placeholder"><span>▶</span><div><b>Video dars</b><small>Video yozilishi qo‘shilmoqda. Hozir matnli nazariya va mashqlar to‘liq mavjud.</small></div></div>
              <section className="theory-block"><h2>Nazariya</h2><p>{lesson.theory}</p></section>
              <section className="formula-block"><h2>Formulalar</h2><div>{lesson.formulas.map((formula) => <code key={formula}>{formula}</code>)}</div></section>
              <section className="sample-block"><span className="eyebrow">MISOL</span><h3>{lesson.sample}</h3><p>{lesson.sampleAnswer}</p></section>
              <details className="glossary-block"><summary>Muhim so‘zlar lug‘ati</summary><div>{lesson.glossary.map(([en, uz]) => <p key={en}><b>{en}</b><span>{uz}</span></p>)}</div></details>
              <section className="quiz-block"><div className="section-heading"><div><span className="eyebrow">MUSTAHKAMLASH</span><h2>5 ta mashq</h2></div><p>Kamida 4/5 to‘g‘ri javob bo‘lsa, mavzu tugallandi va keyingi bosqich ochiladi.</p></div><LessonPlayer lesson={lesson} nextSlug={nextSlug} nextTitle={nextLesson?.title} /></section>
            </article>
            <aside className="lesson-sidebar">
              <div className="panel"><h2>Kurs bo‘limlari</h2>{courseLessons.map((slug, index) => { const item = getLesson(slug); return item ? <Link className={`lesson-nav-item ${slug === lesson.slug ? 'lesson-nav-item--active' : ''}`} href={`/dars/${slug}`} key={slug}><span>{index + 1}</span><b>{item.title}</b></Link> : null; })}</div>
              <div className="sidebar-note">💡 Hint javobni darhol ochmaydi. Avval fikringizni sinab ko‘ring, keyin yordam oling.</div>
            </aside>
          </div>
        </div>
      </main>
      <Footer />
    </>
  );
}
