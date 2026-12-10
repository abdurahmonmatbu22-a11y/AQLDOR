import type { Metadata } from 'next';
import Link from 'next/link';
import { cookies } from 'next/headers';
import { Header } from '@/components/Header';
import { Footer } from '@/components/Footer';
import { LogoutButton } from '@/components/LogoutButton';
import { courses, formatPrice, getLesson } from '@/lib/content';
import { getPlatform } from '@/lib/platform';

export const dynamic = 'force-dynamic';
export const metadata: Metadata = { title: 'Shaxsiy kabinet', robots: { index: false, follow: false } };

type Profile = { id: number; full_name: string; phone: string | null; role: string };
type ProgressItem = { lesson_slug: string; best_score: number; total: number; attempts: number; completed: boolean; mastery: number; updated_at: string };
type ProgressData = { items: ProgressItem[]; summary: { completed: number; total_lessons: number; average_mastery: number; streak: number; attempts: number }; recent: { lesson_slug: string; score: number; total: number; created_at: string }[] };
type OrderData = { items: { id: number; item_title: string; amount: number; status: string; created_at: string }[] };
const apiBase = process.env.API_INTERNAL_URL || 'http://127.0.0.1:8012';

async function getProfile(): Promise<Profile | null> { const session = cookies().get('ziyona_session')?.value; if (!session) return null; try { const response = await fetch(`${apiBase}/api/me`, { headers: { Cookie: `ziyona_session=${session}` }, cache: 'no-store' }); return response.ok ? await response.json() : null; } catch { return null; } }
async function getProgress(session: string): Promise<ProgressData | null> { try { const response = await fetch(`${apiBase}/api/progress`, { headers: { Cookie: `ziyona_session=${session}` }, cache: 'no-store' }); return response.ok ? await response.json() : null; } catch { return null; } }
async function getOrders(session: string): Promise<OrderData | null> { try { const response = await fetch(`${apiBase}/api/orders`, { headers: { Cookie: `ziyona_session=${session}` }, cache: 'no-store' }); return response.ok ? await response.json() : null; } catch { return null; } }
const statusNames: Record<string, string> = { pending: 'Tasdiqlash kutilmoqda', confirmed: 'Tasdiqlangan', rejected: 'Rad etilgan', cancelled: 'Bekor qilingan' };

export default async function DashboardPage() {
  const profile = await getProfile();
  const session = cookies().get('ziyona_session')?.value;
  const [progress, orders, platform] = session && profile ? await Promise.all([getProgress(session), getOrders(session), getPlatform()]) : [null, null, null];
  const nextLesson = progress?.items.find((item) => !item.completed)?.lesson_slug || courses[0].lessons[0];
  const nextCourse = courses.find((course) => course.lessons.includes(nextLesson));
  const progressMap = new Map(progress?.items.map((item) => [item.lesson_slug, item]) || []);
  const staff = profile && ['admin', 'superadmin', 'teacher'].includes(profile.role);

  return <>
    <Header />
    <main className="dashboard"><div className="container">
      <div className="dashboard__head"><div><span className="eyebrow">SHAXSIY KABINET</span><h1>{profile ? `Salom, ${profile.full_name.split(' ')[0]}!` : 'Aqldor kabineti'}</h1><p>{profile ? 'O‘qish yo‘lingiz, bilim xaritangiz va buyurtmalaringiz shu yerda.' : 'Kirish uchun Telegram botdan shaxsiy havola oling.'}</p></div>{profile && <LogoutButton />}</div>
      {profile ? <>
        <div className="stats-grid"><article className="stat-card"><span>🔥</span><div><b>{progress?.summary.streak || 0}</b><small>Ketma-ket kun</small></div></article><article className="stat-card"><span>✓</span><div><b>{progress?.summary.completed || 0}</b><small>Tugallangan dars</small></div></article><article className="stat-card"><span>◎</span><div><b>{progress?.summary.average_mastery || 0}%</b><small>O‘rtacha mastery</small></div></article><article className="stat-card"><span>↗</span><div><b>{progress?.summary.attempts || 0}</b><small>Jami urinish</small></div></article></div>
        <div className="dashboard__grid"><section className="panel"><div className="panel-heading"><h2>Davom ettirish</h2><Link className="text-link" href="/kurslar">Barcha kurslar →</Link></div>{progress?.items.length ? <div className="progress-list">{progress.items.slice(0, 5).map((item) => { const lesson = getLesson(item.lesson_slug); return <Link href={`/dars/${item.lesson_slug}`} className="progress-list__item" key={item.lesson_slug}><span className="progress-list__emoji">{lesson?.emoji || '📘'}</span><div><b>{lesson?.title || item.lesson_slug}</b><small>{item.completed ? 'Tugallandi' : 'Davom etmoqda'} · {item.attempts} urinish</small><div className="progress-track"><span style={{ width: `${item.mastery}%` }} /></div></div><strong>{item.mastery}%</strong></Link>; })}</div> : <div className="continue-card"><span>{getLesson(nextLesson)?.emoji || '📘'}</span><div><small>TAVSIYA ETILADI</small><h3>{getLesson(nextLesson)?.title || 'Birinchi darsni boshlang'}</h3><p>{nextCourse?.title}</p></div><Link className="button button--dark button--small" href={`/dars/${nextLesson}`}>Boshlash →</Link></div>}</section>
          <aside className="panel"><h2>Profil</h2><div className="profile-row"><span>Ism-familiya</span><b>{profile.full_name}</b></div><div className="profile-row"><span>Telefon</span><b>{profile.phone || 'Keltirilmagan'}</b></div><div className="profile-row"><span>Hisob holati</span><b>{profile.role === 'student' ? 'O‘quvchi' : profile.role === 'teacher' ? 'O‘qituvchi' : 'Administrator'}</b></div><div className="profile-row"><span>Tarif</span><b>Bepul</b></div>{staff && <Link className="button button--dark button--small profile-bot" href="/ofis">Virtual ofis →</Link>}{['admin', 'superadmin'].includes(profile.role) && <Link className="button button--dark button--small profile-bot" href="/admin">Admin panel →</Link>}<a className="button button--ghost button--small profile-bot" href="https://t.me/ziyona_bot" target="_blank" rel="noreferrer">Telegram bot ↗</a></aside>
        </div>
        <section className="panel knowledge-map-panel"><div className="panel-heading"><div><span className="eyebrow">BILIM XARITASI</span><h2>Qadam-baqadam mastery</h2></div><span className="tag t-mint">{progress?.summary.completed || 0} / {progress?.summary.total_lessons || 0} tugallandi</span></div><div className="knowledge-map">{courses.filter((course) => course.slug !== 'sat-exam' && course.slug !== 'sat-vocabulary').map((course) => <div className="knowledge-map__course" key={course.slug}><h3>{course.emoji} {course.title}</h3><div className="knowledge-map__nodes">{course.lessons.map((slug, index) => { const item = progressMap.get(slug); const lesson = getLesson(slug); const status = item?.completed ? 'done' : item ? 'current' : index === 0 ? 'current' : 'locked'; return <Link href={`/dars/${slug}`} className={`knowledge-node knowledge-node--${status}`} key={slug}><span>{item?.completed ? '✓' : index + 1}</span><div><b>{lesson?.title || slug}</b><small>{item?.completed ? `${item.mastery}% mastery` : status === 'current' ? 'Davom ettirish' : 'Ochish uchun oldingisini tugatish'}</small></div></Link>; })}</div></div>)}</div></section>
        <div className="dashboard__grid dashboard__grid--lower" style={{ marginTop: 22 }}><section className="panel"><h2>So‘nggi faollik</h2>{progress?.recent.length ? <div className="activity-list">{progress.recent.map((item, index) => <div key={`${item.created_at}-${index}`}><span>{getLesson(item.lesson_slug)?.emoji || '📝'}</span><p><b>{getLesson(item.lesson_slug)?.title || item.lesson_slug.replace('exam-full', 'To‘liq imtihon').replace(/^exam-/, 'Imtihon moduli ')}</b><small>{new Date(item.created_at).toLocaleString('uz-UZ')}</small></p><strong>{item.score}/{item.total}</strong></div>)}</div> : <p className="muted">Hali faollik yo‘q. Birinchi darsni tugatib natijani saqlang.</p>}</section><section className="panel"><h2>Buyurtmalarim</h2>{orders?.items.length ? <div className="order-list">{orders.items.map((order) => <div key={order.id}><p><b>{order.item_title}</b><small>{statusNames[order.status] || order.status}</small></p><strong>{formatPrice(order.amount)}</strong></div>)}</div> : <div className="empty-state empty-state--small"><p>Hali buyurtma yo‘q.</p><Link className="text-link" href="/kutubxona">Kutubxonaga o‘tish →</Link></div>}</section></div>
        {platform && platform.subjects.some((subject) => subject.custom) && <section className="panel" style={{ marginTop: 22 }}><h2>Yangi fanlar</h2><div className="subjects-grid">{platform.subjects.filter((subject) => subject.custom).map((subject) => <Link href={`/fan/${subject.slug}`} className="sec-card" key={subject.slug}><div><div className="sec-ico">{subject.emoji}</div><h3>{subject.title}</h3><p>{subject.description}</p></div><span className="sec-card__link">Bo‘limga kirish →</span></Link>)}</div></section>}
      </> : <section className="panel"><div className="empty-state"><div className="empty-state__icon">A</div><h3>Avval Telegram botda ro‘yxatdan o‘ting</h3><p>Saytda alohida parol yo‘q. Bot ro‘yxatdan o‘tkazgach, sizga 10 daqiqa amal qiladigan shaxsiy kirish havolasini yuboradi.</p><a className="button button--dark" href="https://t.me/ziyona_bot" target="_blank" rel="noreferrer">Aqldor bot ni ochish ↗</a><p style={{ marginTop: 18, marginBottom: 0 }}>Botda <b>/akademiya</b> buyrug‘ini yuboring.</p></div></section>}
      <div style={{ marginTop: 25 }}><Link className="text-link" href="/">← Bosh sahifa</Link></div>
    </div></main>
    <Footer />
  </>;
}
