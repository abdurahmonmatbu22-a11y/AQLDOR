import type { Metadata } from 'next';
import Link from 'next/link';
import { cookies } from 'next/headers';
import { Header } from '@/components/Header';
import { Footer } from '@/components/Footer';
import { TestImportClient } from '@/components/TestImportClient';
import { getPlatform } from '@/lib/platform';

export const dynamic = 'force-dynamic';
export const metadata: Metadata = { title: 'Virtual ofis', robots: { index: false, follow: false } };

type Profile = { id: number; full_name: string; role: string };
const apiBase = process.env.API_INTERNAL_URL || 'http://127.0.0.1:8012';

export default async function OfficePage() {
  const session = cookies().get('ziyona_session')?.value;
  let profile: Profile | null = null;
  if (session) {
    try { const response = await fetch(`${apiBase}/api/me`, { headers: { Cookie: `ziyona_session=${session}` }, cache: 'no-store' }); if (response.ok) profile = await response.json(); } catch { /* ignored */ }
  }
  const allowed = profile && ['admin', 'superadmin', 'teacher'].includes(profile.role);
  const platform = await getPlatform();
  return <><Header /><main className="admin-page"><div className="container"><div className="dashboard__head"><div><span className="eyebrow">VIRTUAL OFIS</span><h1>Test ishlab chiqish xonasi</h1><p>Fayldan import, oldindan ko‘rish, tasdiqlash va testlar tarixi.</p></div><div className="header__actions"><Link className="button button--ghost button--small" href="/malumot">Ma’lumot markazi</Link>{profile?.role !== 'teacher' && <Link className="button button--dark button--small" href="/admin">Admin panel</Link>}</div></div>{allowed && platform ? <TestImportClient subjects={platform.subjects} role={profile!.role} /> : <section className="panel"><div className="empty-state"><div className="empty-state__icon">🏢</div><h3>Virtual ofis faqat xodimlar uchun</h3><p>Test qo‘shish uchun admin yoki o‘qituvchi huquqi bilan Telegram botdan kirish kerak.</p><a className="button button--dark" href="https://t.me/ziyona_bot" target="_blank" rel="noreferrer">Aqldor bot ↗</a></div></section>}</div></main><Footer /></>;
}
