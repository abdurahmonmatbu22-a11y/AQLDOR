import type { Metadata } from 'next';
import Link from 'next/link';
import { Header } from '@/components/Header';
import { Footer } from '@/components/Footer';
import { CatalogClient } from '@/components/CatalogClient';
import { subjects } from '@/lib/content';

export const metadata: Metadata = { title: 'Kurslar', description: 'Aqldor: SAT, matematika, ingliz tili va rus tili kurslari.' };

export default function CoursesPage() {
  return (
    <>
      <Header />
      <main>
        <section className="page-hero">
          <div className="container">
            <span className="eyebrow">KURS TANLOVI</span>
            <h1>Maqsadingizga yo‘l.<br />Bir tizimda barcha fanlar.</h1>
            <p>SAT, matematika, ingliz va rus tili. Har kursda qisqa nazariya, tushunarli misol, hint va 5 talik mashq bor.</p>
            <div className="subject-strip">
              {subjects.map((subject) => <span key={subject.slug}><b>{subject.emoji}</b>{subject.title}</span>)}
            </div>
          </div>
        </section>
        <section className="container catalog-section">
          <CatalogClient />
          <div className="catalog-bottom"><Link className="text-link" href="/">← Bosh sahifa</Link></div>
        </section>
      </main>
      <Footer />
    </>
  );
}
