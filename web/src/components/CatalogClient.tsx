'use client';

import { useMemo, useState } from 'react';
import { CourseCard } from './CourseCard';
import { courses, subjects } from '@/lib/content';

const filters = [
  { id: 'all', label: 'Barchasi' },
  { id: 'free', label: 'Bepul' },
  { id: 'paid', label: 'Pullik' },
  ...subjects.filter((subject) => subject.slug !== 'library').map((subject) => ({ id: subject.slug, label: subject.title })),
];

export function CatalogClient() {
  const [active, setActive] = useState('all');
  const visible = useMemo(() => courses.filter((course) => {
    if (active === 'all') return true;
    if (active === 'free') return course.isFree;
    if (active === 'paid') return !course.isFree;
    return course.category.toLowerCase() === active;
  }), [active]);

  return (
    <>
      <div className="catalog-filters" role="tablist" aria-label="Kurs filtrlari">
        {filters.map((filter) => (
          <button key={filter.id} type="button" className={`filter-chip ${active === filter.id ? 'filter-chip--active' : ''}`} onClick={() => setActive(filter.id)}>
            {filter.label}
          </button>
        ))}
      </div>
      <div className="catalog-grid">
        {visible.map((course) => <CourseCard key={course.slug} course={course} />)}
      </div>
      {visible.length === 0 && <div className="empty-state"><h3>Bu bo‘limda hozircha kurs yo‘q</h3><p>Yangi kurslar Aqldor bot orqali e’lon qilinadi.</p></div>}
    </>
  );
}
