import type { Metadata } from 'next';
import Link from 'next/link';
import { Header } from '@/components/Header';
import { Footer } from '@/components/Footer';
import { getPlatform } from '@/lib/platform';

export const dynamic = 'force-dynamic';
export const metadata: Metadata = { title: 'Ma’lumot markazi', description: 'Aqldor haqida, virtual ofis, aloqa va boshqaruv.' };

export default async function InfoPage() {
  const platform = await getPlatform();
  const company = platform?.company;
  return <>
    <Header />
    <main>
      <section className="page-hero page-hero--compact"><div className="container"><span className="eyebrow">MA’LUMOTLAR MARKAZI</span><h1>Aqldor haqida.<br />Rahbariyat va aloqa.</h1><p>O‘quv markaz ma’lumotlari, virtual ofis va test qo‘shish bo‘limlari.</p></div></section>
      <section className="container info-section">
        <div className="info-grid"><article className="panel"><span className="info-icon">🎯</span><h2>Bizning maqsad</h2><p>{company?.about || 'Har bir o‘quvchi mavzuni haqiqatan tushunishi kerak. Qisqa nazariya, tushunarli misol, hint va mashqdan iborat tizimli darslar.'}</p></article><article className="panel"><span className="info-icon">📈</span><h2>Tizimli yondashuv</h2><p>Bilim xaritasi, mastery, progress va streak yordamida har kuni kichik, ammo aniq qadam qo‘yasiz. {company?.terms}</p></article><article className="panel"><span className="info-icon">🏢</span><h2>Virtual ofis</h2><p>Admin va o‘qituvchilar uchun test import, oldindan ko‘rish va tasdiqlash xonasi. Foydalanuvchilar boshqaruvi admin panelda.</p><div className="hero__actions"><Link className="button button--dark button--small" href="/ofis">Virtual ofisga kirish →</Link><Link className="button button--ghost button--small" href="/admin">Admin panel</Link></div></article></div>
        <div className="info-team panel" style={{ marginTop: 20 }}><h2>Rahbariyat</h2><div className="info-team__grid"><div><span>Asoschi</span><b>{company?.founder || 'Ismoilov Abdurahmon'}</b></div><div><span>Direktor</span><b>{company?.director || 'Ismoilov Abdurahmon'}</b></div><div><span>Menejer</span><b>{company?.manager || '—'}</b></div><div><span>Platforma admini</span><b>{company?.admin_name || 'Ismoilov Abdurahmon'}</b></div><div><span>Jamoa</span><b>{company?.team || 'Aqldor o‘qituvchilari jamoasi'}</b></div><div><span>Hamkorlar</span><b>{company?.partners || '—'}</b></div></div></div>
        <div className="contact-card"><div><span className="eyebrow">ALOQA</span><h2>Savollaringiz bormi?</h2><p>Aqldor bot ga yozing yoki quyidagi raqamga qo‘ng‘iroq qiling.</p></div><div className="contact-card__details"><a href="https://t.me/ziyona_bot" target="_blank" rel="noreferrer">Telegram: Aqldor bot ↗</a><a href={`tel:${(company?.phone || '+998771567805').replace(/\s/g, '')}`}>{company?.phone || '+998 77 156 78 05'}</a><span>Tuzuvchi: {company?.founder || 'Ismoilov Abdurahmon'}</span></div></div>
      </section>
    </main>
    <Footer />
  </>;
}
