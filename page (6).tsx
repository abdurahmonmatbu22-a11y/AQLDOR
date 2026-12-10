import type { Metadata } from 'next';
import Link from 'next/link';
import { notFound } from 'next/navigation';
import { Header } from '@/components/Header';
import { Footer } from '@/components/Footer';
import { OrderButton } from '@/components/OrderButton';
import { courses, formatPrice, getCourse, getLesson } from '@/lib/content';

type Props = { params: { slug: string } };

export function generateStaticParams() {
  return courses.map((course) => ({ slug: course.slug }));
}

export function generateMetadata({ params }: Props): Metadata {
  const course = getCourse(params.slug);
  return { title: course?.title || 'Kurs', description: course?.description };
}

export default function CoursePage({ params }: Props) {
  const course = getCourse(params.slug);
  if (!course) notFound();
  const lessonItems = course.lessons.map((slug) => getLesson(slug)).filter(Boolean);

  return (
    <>
      <Header />
      <main>
        <section className={`course-hero course-hero--${course.color}`}>
          <div className="container course-hero__grid">
            <div>
              <Link className="text-link" href="/kurslar">← Barcha kurslar</Link>
              <span className="eyebrow">{course.category} · {course.level}</span>
              <h1>{course.title}</h1>
              <p>{course.description}</p>
              <div className="course-hero__facts"><span>✓ {course.lessons.length} ta bo‘lim</span><span>✓ 5 mashq har mavzuda</span><span>✓ 4/5 mastery mezoni</span></div>
              <div className="hero__actions">
                {course.slug === 'sat-vocabulary' ? <Link className="button button--dark" href="/vocabulary">Kartochkalarni boshlash →</Link> : course.slug === 'sat-exam' ? <Link className="button button--dark" href="/imtihon">Imtihonni boshlash →</Link> : <Link className="button button--dark" href={`/dars/${course.lessons[0]}`}>Bepul darsni boshlash →</Link>}
                {!course.isFree && <OrderButton itemType="course" itemSlug={course.slug} title={course.title} price={course.price} label={`${formatPrice(course.price)} · Sotib olish`} className="button button--ghost" />}
              </div>
            </div>
            <div className="course-hero__art"><span>{course.emoji}</span><div className="course-hero__badge"><b>{course.isFree ? 'Bepul' : formatPrice(course.price)}</b><small>{course.isFree ? 'Boshlang‘ich mavzular ochiq' : 'Admin tasdiqlash orqali'}</small></div></div>
          </div>
        </section>

        <section className="section">
          <div className="container course-detail__grid">
            <div>
              <div className="section-heading"><div><span className="eyebrow">O‘QUV REJASI</span><h2>Qadam-baqadam bilim xaritasi</h2></div></div>
              <div className="syllabus">
                {course.slug === 'sat-vocabulary' && <Link href="/vocabulary" className="syllabus-item"><span>01</span><div><b>20 ta asosiy so‘z</b><small>Kartochka, talaffuz, ma’no va test</small></div><b>→</b></Link>}
                {course.slug === 'sat-exam' && <Link href="/imtihon" className="syllabus-item"><span>01</span><div><b>4 modullik imtihon</b><small>Reading & Writing va Math</small></div><b>→</b></Link>}
                {lessonItems.map((lesson, index) => lesson && (
                  <Link href={`/dars/${lesson.slug}`} className="syllabus-item" key={lesson.slug}>
                    <span>{String(index + 1).padStart(2, '0')}</span>
                    <div><b>{lesson.emoji} {lesson.title}</b><small>Nazariya · formula · misol · 5 mashq</small></div>
                    <b>→</b>
                  </Link>
                ))}
              </div>
            </div>
            <aside className="panel course-sidebar">
              <h2>Bu kursda nima bor?</h2>
              <ul className="check-list"><li>Qisqa va tushunarli nazariya</li><li>Formulalar va lug‘at</li><li>Javobni ochmaydigan hint</li><li>5 ta interaktiv mashq</li><li>Mastery va progress saqlash</li></ul>
              <div className="sidebar-note">Saytda alohida parol yo‘q. Telegram botdan olingan shaxsiy havola orqali kirasiz.</div>
              <a className="button button--dark" href="https://t.me/ziyona_bot" target="_blank" rel="noreferrer">Aqldor bot ↗</a>
            </aside>
          </div>
        </section>
      </main>
      <Footer />
    </>
  );
}
