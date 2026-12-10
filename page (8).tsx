import type { Metadata } from 'next';
import Link from 'next/link';
import { Header } from '@/components/Header';
import { Footer } from '@/components/Footer';
import { OrderButton } from '@/components/OrderButton';
import { books as staticBooks, formatPrice } from '@/lib/content';
import { getPlatform } from '@/lib/platform';

export const dynamic = 'force-dynamic';
export const metadata: Metadata = { title: 'Kutubxona', description: 'Aqldor qo‘llanmalari va imtihon to‘plamlari.' };

export default async function LibraryPage() {
  const platform = await getPlatform();
  const books = platform?.books || staticBooks;
  return <>
    <Header />
    <main>
      <section className="page-hero page-hero--compact"><div className="container"><span className="eyebrow">KUTUBXONA</span><h1>Bilim do‘stingiz.<br />Har doim yoningizda.</h1><p>Qisqa nazariya, formulalar va mashqlarni bir joyda jamlagan qo‘llanmalar. Buyurtma admin tomonidan tasdiqlanadi.</p></div></section>
      <section className="container library-section"><div className="library-grid">{books.map((book) => <article className="book-card" key={book.slug}><div className={`book-cover book-cover--${book.color}`}><span>{book.emoji}</span><small>AQLDOR</small></div><div className="book-card__body"><h2>{book.title}</h2><p>{book.desc}</p><b>{formatPrice(book.price)}</b><OrderButton itemType="book" itemSlug={book.slug} title={book.title} price={book.price} label="Buyurtma berish" className="button button--dark button--small" /></div></article>)}</div><div className="notice">To‘lov API hozir ulanmagan. Buyurtma yuborilgach admin bilan bog‘lanib, to‘lovni tasdiqlaysiz. Shaxsiy parolingiz saytda saqlanmaydi.</div><Link className="text-link" href="/kurslar">← Kurslarga qaytish</Link></section>
    </main>
    <Footer />
  </>;
}
