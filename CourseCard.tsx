import Link from 'next/link';
import { Course, formatPrice } from '@/lib/content';

export function CourseCard({ course }: { course: Course }) {
  return (
    <article className="course-card course-card--rich">
      <div className={`course-card__art course-card__art--${course.color}`}>
        <span className="course-emoji" aria-hidden="true">{course.emoji}</span>
        <span className="pill">{course.isFree ? 'Bepul kirish' : formatPrice(course.price)}</span>
      </div>
      <div className="course-card__body">
        <span className="course-category">{course.category} · {course.level}</span>
        <h3>{course.title}</h3>
        <p>{course.description}</p>
        <div className="course-card__footer">
          <span>{course.lessons.length} ta bo‘lim</span>
          <Link href={`/kurslar/${course.slug}`}>Batafsil <b>→</b></Link>
        </div>
      </div>
    </article>
  );
}
