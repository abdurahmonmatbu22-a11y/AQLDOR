import type { Metadata } from 'next';
import { Header } from '@/components/Header';
import { Footer } from '@/components/Footer';
import { VocabularyClient } from '@/components/VocabularyClient';

export const metadata: Metadata = { title: 'SAT Vocabulary', description: 'Kartochkalar, talaffuz va vocabulary test.' };

export default function VocabularyPage() {
  return (
    <>
      <Header />
      <main>
        <section className="page-hero page-hero--compact"><div className="container"><span className="eyebrow">SAT VOCABULARY</span><h1>So‘zlarni eslab qoling.<br />Kontekstda tushuning.</h1><p>Kartochka, talaffuz va qisqa test bilan so‘z boyligingizni kundalik mustahkamlash.</p></div></section>
        <section className="container vocabulary-page"><VocabularyClient /></section>
      </main>
      <Footer />
    </>
  );
}
