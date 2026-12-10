import Link from 'next/link';
import { Header } from '@/components/Header';
import { Footer } from '@/components/Footer';

export default function NotFound() {
  return <><Header /><main className="auth-page"><div className="auth-card"><span className="eyebrow">404</span><h1>Sahifa topilmadi</h1><p>Qidirgan sahifangiz ko‘chirilgan yoki manzili noto‘g‘ri bo‘lishi mumkin.</p><Link className="button button--dark" href="/">Bosh sahifaga qaytish</Link></div></main><Footer /></>;
}
