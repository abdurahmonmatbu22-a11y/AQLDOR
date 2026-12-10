import type { Metadata } from 'next';
import Link from 'next/link';
import { notFound } from 'next/navigation';
import { Header } from '@/components/Header';
import { Footer } from '@/components/Footer';
import { CourseCard } from '@/components/CourseCard';
import { courses, lessons, subjects as staticSubjects } from '@/lib/content';
import { getPlatform } from '@/lib/platform';

export const dynamic = 'force-dynamic';
type Props = { params: { slug: string } };

export async function generateMetadata({ params }: Props): Promise<Metadata> {
  const platform = await getPlatform();
  const subject = platform?.subjects.find((item) => item.slug === params.slug) || staticSubjects.find((item) => item.slug === params.slug);
  return { title: subject?.title || 'Fan', description: subject?.description };
}

export default async function SubjectPage({ params }: Props) {
  const platform = await getPlatform();
  const subject = platform?.subjects.find((item) => item.slug === params.slug) || staticSubjects.find((item) => item.slug === params.slug);
  if (!subject) notFound();
  const subjectCourses = courses.filter((course) => course.category === subject.title);
  const subjectLessons = lessons.filter((lesson) => subjectCourses.some((course) => course.slug === lesson.courseSlug));
  const tests = platform?.tests.filter((test) => test.subject_slug === subject.slug || test.section === subject.title) || [];
  const accent = 'accent' in subject && subject.accent ? subject.accent : '#159a58';
  const soft = 'soft' in subject && subject.soft ? subject.soft : '#eafbf2';
  return (
    <>
      <Header />
      <main>
        <section className="subject-hero" style={{ '--subject-accent': accent, '--subject-soft': soft } as React.CSSProperties}>
          <div className="container"><Link className="text-link" href="/">← Bosh sahifa</Link><div className="subject-hero__content"><div className="subject-hero__icon">{subject.emoji}</div><div><span className="eyebrow">FAN MARKAZI</span><h1>{subject.title}</h1><p>{subject.description}</p><div className="subject-hero__facts"><span>{subjectCourses.length || subjectLessons.length} ta kurs/mavzu</span><span>{tests.length} ta test</span><span>4/5 mastery mezoni</span></div></div></div></div>
        </section>
        <section className="section"><div className="container">
          {subjectCourses.length > 0 && <><div className="hub-section-title"><div><span className="eyebrow">KURSLAR</span><h2>Qadam-baqadam o‘quv rejasi.</h2></div></div><div className="course-grid">{subjectCourses.map((course) => <CourseCard key={course.slug} course={course} />)}</div></>}
          {subjectLessons.length > 0 && <div style={{ marginTop: 45 }}><div className="hub-section-title"><div><span className="eyebrow">MAVZULAR</span><h2>Bo‘limlar va mashqlar.</h2></div></div><div className="syllabus">{subjectLessons.map((lesson, index) => <Link className="syllabus-item" key={lesson.slug} href={`/dars/${lesson.slug}`}><span>{String(index + 1).padStart(2, '0')}</span><div><b>{lesson.emoji} {lesson.title}</b><small>Nazariya · formula · misol · 5 mashq</small></div><b>→</b></Link>)}</div></div>}
          {tests.length > 0 && <div style={{ marginTop: 45 }}><div className="hub-section-title"><div><span className="eyebrow">TESTLAR</span><h2>Bilimingizni sinang.</h2></div></div><div className="course-grid">{tests.map((test) => <article className="panel custom-test-card" key={test.id}><span className="tag t-purple">{test.section}</span><h3>{test.name}</h3><p>{test.total_questions} savol · {test.total_minutes} daqiqa</p><Link className="button button--dark button--small" href={`/test/${test.id}`}>Boshlash →</Link></article>)}</div></div>}
          {!subjectCourses.length && !subjectLessons.length && !tests.length && <div className="empty-state"><div className="empty-state__icon">{subject.emoji}</div><h3>Bu fan bo‘yicha materiallar tez orada qo‘shiladi</h3><p>Yangi mavzular va testlar Aqldor bot orqali e’lon qilinadi.</p><a className="button button--dark" href="https://t.me/ziyona_bot" target="_blank" rel="noreferrer">Botdan xabar olish ↗</a></div>}
        </div></section>
      </main>
      <Footer />
    </>
  );
}
