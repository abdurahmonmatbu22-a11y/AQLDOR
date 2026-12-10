import type { Metadata } from 'next';
import { notFound } from 'next/navigation';
import { Header } from '@/components/Header';
import { Footer } from '@/components/Footer';
import { CustomTestClient } from '@/components/CustomTestClient';
import { getPlatform } from '@/lib/platform';

export const dynamic = 'force-dynamic';
type Props = { params: { id: string } };

export async function generateMetadata({ params }: Props): Promise<Metadata> {
  const platform = await getPlatform();
  const test = platform?.tests.find((item) => item.id === params.id);
  return { title: test?.name || 'Test', description: test ? `${test.total_questions} savol, ${test.total_minutes} daqiqa.` : undefined };
}

export default async function TestPage({ params }: Props) {
  const platform = await getPlatform();
  const test = platform?.tests.find((item) => item.id === params.id);
  if (!test) notFound();
  return <><Header /><main><section className="page-hero page-hero--compact"><div className="container"><span className="eyebrow">{test.section}</span><h1>{test.name}</h1><p>{test.modules.length} modul · {test.total_questions} savol · {test.total_minutes} daqiqa. Javoblar server tomonda tekshiriladi.</p></div></section><section className="container exam-page"><CustomTestClient test={test} /></section></main><Footer /></>;
}
