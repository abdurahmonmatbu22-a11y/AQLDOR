import type { Metadata } from 'next';
import { Header } from '@/components/Header';
import { Footer } from '@/components/Footer';
import { ExamClient } from '@/components/ExamClient';
import { examModules, getPublicExamQuestions } from '@/lib/content';

export const metadata: Metadata = { title: 'Real Test Exam', description: '4 modullik SAT imtihoni, taymer va Desmos.' };

export default function ExamPage() {
  return (
    <>
      <Header />
      <main>
        <section className="page-hero page-hero--compact"><div className="container"><span className="eyebrow">REAL TEST EXAM</span><h1>O‘zingizni sinab ko‘ring.<br />Natijani aniq ko‘ring.</h1><p>4 modul, taymer va 1600 ballik natija. Imtihon natijasi Telegram hisobingizga saqlanadi.</p></div></section>
        <section className="container exam-page"><ExamClient modules={examModules} questions={getPublicExamQuestions()} /></section>
      </main>
      <Footer />
    </>
  );
}
