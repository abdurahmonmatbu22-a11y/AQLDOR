import type { Metadata } from 'next';
import Link from 'next/link';
import { cookies } from 'next/headers';
import { Header } from '@/components/Header';
import { Footer } from '@/components/Footer';
import { AdminClient } from '@/components/AdminClient';

export const dynamic = 'force-dynamic';
export const metadata: Metadata = { title: 'Admin panel', robots: { index: false, follow: false } };

type Profile = { full_name: string; role: string };

async function getProfile(): Promise<Profile | null> {
  const session = cookies().get('ziyona_session')?.value;
  if (!session) return null;
  try {
    const response = await fetch(`${process.env.API_INTERNAL_URL || 'http://127.0.0.1:8012'}/api/me`, { headers: { Cookie: `ziyona_session=${session}` }, cache: 'no-store' });
    return response.ok ? await response.json() : null;
  } catch { return null; }
}

export default async function AdminPage() {
  const profile = await getProfile();
  const allowed = profile && ['admin', 'superadmin'].includes(profile.role);
  return (
    <>
      <Header />
      <main className="admin-page">
        <div className="container">
          <div className="dashboard__head"><div><span className="eyebrow">Aqldor boshqaruvi</span><h1>Admin panel</h1><p>CRM, kontent, testlar, dizayn, reklama va amallar jurnali.</p></div><div className="header__actions"><Link className="button button--ghost button--small" href="/ofis">Virtual ofis</Link><Link className="button button--ghost button--small" href="/kabinet">Kabinet</Link></div></div>
          {allowed ? <AdminClient /> : <section className="panel"><div className="empty-state"><div className="empty-state__icon">🔒</div><h3>Bu bo‘lim faqat adminlar uchun</h3><p>{profile ? 'Hisobingizda admin huquqi yo‘q.' : 'Avval Telegram botdan shaxsiy havola orqali kirish kerak.'}</p><a className="button button--dark" href="https://t.me/ziyona_bot" target="_blank" rel="noreferrer">Aqldor bot ↗</a></div></section>}
        </div>
      </main>
      <Footer />
    </>
  );
}
