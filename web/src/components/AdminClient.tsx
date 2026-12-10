'use client';

import { FormEvent, useCallback, useEffect, useMemo, useState } from 'react';
import { formatPrice } from '@/lib/content';
import type { Ad, Company, PublicBook, PublicSubject, PublicTest } from '@/lib/platform';
import type { Design } from './DesignProvider';
import { DesignDrawer } from './DesignDrawer';

type Overview = { total_users: number; active_learners: number; total_attempts: number; completed_lessons: number; total_orders: number; pending_orders: number; confirmed_revenue: number };
type AdminUser = { id: number; telegram_id: number; full_name: string; phone: string | null; role: string; is_blocked: boolean; created_at: string; last_login_at: string | null; attempts: number; completed: number; mastery: number; last_attempt_at: string | null };
type AdminOrder = { id: number; full_name: string; telegram_id: number; item_title: string; amount: number; status: string; phone: string | null; note: string | null; created_at: string };
type Action = { id: number; action: string; detail: Record<string, unknown>; created_at: string };
type Tab = 'overview' | 'users' | 'orders' | 'content' | 'tests' | 'design' | 'activity';
type SiteState = { design: Design; ad: Ad; company: Company; custom_subjects: PublicSubject[]; custom_tests: PublicTest[]; custom_books: PublicBook[] };

const statusNames: Record<string, string> = { pending: 'Kutilmoqda', confirmed: 'Tasdiqlangan', rejected: 'Rad etilgan', cancelled: 'Bekor qilingan' };
const testStatusNames: Record<string, string> = { pending: 'Tasdiqlash kutilmoqda', approved: 'Faol', rejected: 'Rad etilgan' };
const tabs: { id: Tab; label: string }[] = [
  { id: 'overview', label: '📊 Umumiy holat' }, { id: 'users', label: '👥 Foydalanuvchilar' }, { id: 'orders', label: '🧾 Buyurtmalar' },
  { id: 'content', label: '📚 Kontent' }, { id: 'tests', label: '📝 Testlar' }, { id: 'design', label: '🎨 Dizayn va reklama' }, { id: 'activity', label: '🛡 Amallar jurnali' },
];

async function readJson(response: Response) { const data = await response.json(); if (!response.ok) throw new Error(data.detail || 'So‘rov bajarilmadi.'); return data; }

export function AdminClient() {
  const [tab, setTab] = useState<Tab>('overview');
  const [overview, setOverview] = useState<Overview | null>(null);
  const [users, setUsers] = useState<AdminUser[]>([]);
  const [orders, setOrders] = useState<AdminOrder[]>([]);
  const [state, setState] = useState<SiteState | null>(null);
  const [tests, setTests] = useState<PublicTest[]>([]);
  const [actions, setActions] = useState<Action[]>([]);
  const [me, setMe] = useState<{ id: number } | null>(null);
  const [search, setSearch] = useState('');
  const [userFilter, setUserFilter] = useState('all');
  const [loading, setLoading] = useState(true);
  const [message, setMessage] = useState('');
  const [error, setError] = useState(false);
  const [drawer, setDrawer] = useState(false);
  const [subjectForm, setSubjectForm] = useState({ name: '', description: '', icon: '📚', accent: '#7c3aed', soft: '#f3eeff' });
  const [bookForm, setBookForm] = useState({ title: '', price: 0, desc: '', emoji: '📘', color: 'purple' });
  const [companyForm, setCompanyForm] = useState<Company | null>(null);
  const [adForm, setAdForm] = useState<Ad | null>(null);

  const load = useCallback(async () => {
    setLoading(true);
    try {
      const [overviewResponse, usersResponse, ordersResponse, platformResponse, testsResponse, actionsResponse, meResponse] = await Promise.all([
        fetch('/api/admin/overview', { cache: 'no-store' }), fetch('/api/admin/users', { cache: 'no-store' }), fetch('/api/admin/orders', { cache: 'no-store' }),
        fetch('/api/admin/platform', { cache: 'no-store' }), fetch('/api/admin/tests', { cache: 'no-store' }), fetch('/api/admin/actions', { cache: 'no-store' }), fetch('/api/me', { cache: 'no-store' }),
      ]);
      if (!overviewResponse.ok || !usersResponse.ok || !ordersResponse.ok || !platformResponse.ok || !testsResponse.ok || !actionsResponse.ok) throw new Error('Ma’lumotlarni yuklab bo‘lmadi.');
      setOverview(await readJson(overviewResponse)); setUsers((await readJson(usersResponse)).items); setOrders((await readJson(ordersResponse)).items);
      const platformData = await readJson(platformResponse); setState(platformData.state); setCompanyForm(platformData.state.company); setAdForm(platformData.state.ad);
      setTests((await readJson(testsResponse)).items); setActions((await readJson(actionsResponse)).items); if (meResponse.ok) setMe(await readJson(meResponse));
    } catch (err) { setMessage(err instanceof Error ? err.message : 'Xatolik yuz berdi.'); setError(true); }
    finally { setLoading(false); }
  }, []);

  useEffect(() => { void load(); }, [load]);

  const visibleUsers = useMemo(() => users.filter((user) => {
    const matchesSearch = `${user.full_name} ${user.phone || ''} ${user.telegram_id}`.toLowerCase().includes(search.toLowerCase());
    const matchesFilter = userFilter === 'all' || (userFilter === 'active' ? user.attempts > 0 : userFilter === 'new' ? user.attempts === 0 : userFilter === 'blocked' ? user.is_blocked : user.role === userFilter);
    return matchesSearch && matchesFilter;
  }), [users, search, userFilter]);

  async function updateOrder(id: number, status: string) {
    setMessage(''); setError(false);
    try { await readJson(await fetch(`/api/admin/orders/${id}/status`, { method: 'POST', headers: { 'Content-Type': 'application/json' }, body: JSON.stringify({ status }) })); await load(); }
    catch (err) { setMessage(err instanceof Error ? err.message : 'Xatolik.'); setError(true); }
  }

  async function updateUser(id: number, payload: { role?: string; is_blocked?: boolean }) {
    setMessage(''); setError(false);
    try { await readJson(await fetch(`/api/admin/users/${id}`, { method: 'PATCH', headers: { 'Content-Type': 'application/json' }, body: JSON.stringify(payload) })); await load(); }
    catch (err) { setMessage(err instanceof Error ? err.message : 'Xatolik.'); setError(true); }
  }

  async function createSubject(event: FormEvent) {
    event.preventDefault(); setMessage(''); setError(false);
    try { await readJson(await fetch('/api/admin/subjects', { method: 'POST', headers: { 'Content-Type': 'application/json' }, body: JSON.stringify(subjectForm) })); setSubjectForm({ name: '', description: '', icon: '📚', accent: '#7c3aed', soft: '#f3eeff' }); setMessage('Yangi fan qo‘shildi.'); await load(); }
    catch (err) { setMessage(err instanceof Error ? err.message : 'Xatolik.'); setError(true); }
  }

  async function deleteSubject(slug: string) {
    if (!window.confirm('Fan va unga tegishli testlar o‘chirilsinmi?')) return;
    try { await readJson(await fetch(`/api/admin/subjects/${slug}`, { method: 'DELETE' })); await load(); } catch (err) { setMessage(err instanceof Error ? err.message : 'Xatolik.'); setError(true); }
  }

  async function createBook(event: FormEvent) {
    event.preventDefault(); setMessage(''); setError(false);
    try { await readJson(await fetch('/api/admin/books', { method: 'POST', headers: { 'Content-Type': 'application/json' }, body: JSON.stringify(bookForm) })); setBookForm({ title: '', price: 0, desc: '', emoji: '📘', color: 'purple' }); setMessage('Yangi kitob qo‘shildi.'); await load(); }
    catch (err) { setMessage(err instanceof Error ? err.message : 'Xatolik.'); setError(true); }
  }

  async function deleteBook(slug: string) {
    if (!window.confirm('Kitob o‘chirilsinmi?')) return;
    try { await readJson(await fetch(`/api/admin/books/${slug}`, { method: 'DELETE' })); await load(); } catch (err) { setMessage(err instanceof Error ? err.message : 'Xatolik.'); setError(true); }
  }

  async function saveCompany(event: FormEvent) {
    event.preventDefault(); if (!companyForm) return; setMessage(''); setError(false);
    try { await readJson(await fetch('/api/admin/company', { method: 'PUT', headers: { 'Content-Type': 'application/json' }, body: JSON.stringify(companyForm) })); setMessage('Markaz ma’lumotlari saqlandi.'); }
    catch (err) { setMessage(err instanceof Error ? err.message : 'Xatolik.'); setError(true); }
  }

  async function saveAd(event: FormEvent) {
    event.preventDefault(); if (!adForm) return; setMessage(''); setError(false);
    try { await readJson(await fetch('/api/admin/ad', { method: 'PUT', headers: { 'Content-Type': 'application/json' }, body: JSON.stringify(adForm) })); setMessage('Reklama saqlandi.'); }
    catch (err) { setMessage(err instanceof Error ? err.message : 'Xatolik.'); setError(true); }
  }

  async function uploadAdMedia(event: React.ChangeEvent<HTMLInputElement>, kind: 'image_key' | 'video_key') {
    const file = event.target.files?.[0]; if (!file || !adForm) return;
    const max = kind === 'video_key' ? 20 : 5;
    if (file.size > max * 1024 * 1024 || !(kind === 'video_key' ? file.type.startsWith('video/') : file.type.startsWith('image/'))) { setMessage(`Fayl turi yoki hajmi noto‘g‘ri (max ${max} MB).`); setError(true); return; }
    const reader = new FileReader(); reader.onload = async () => {
      try { const data = await readJson(await fetch('/api/admin/media', { method: 'POST', headers: { 'Content-Type': 'application/json' }, body: JSON.stringify({ data_url: reader.result }) })); setAdForm((current) => current ? { ...current, [kind]: data.key } : current); setMessage('Media yuklandi. Reklamani saqlashni unutmang.'); setError(false); }
      catch (err) { setMessage(err instanceof Error ? err.message : 'Xatolik.'); setError(true); }
    }; reader.readAsDataURL(file);
  }

  async function updateTest(id: string, payload: { status?: string; hidden?: boolean }) {
    try { await readJson(await fetch(`/api/admin/tests/${id}`, { method: 'PATCH', headers: { 'Content-Type': 'application/json' }, body: JSON.stringify(payload) })); await load(); }
    catch (err) { setMessage(err instanceof Error ? err.message : 'Xatolik.'); setError(true); }
  }

  async function deleteTest(id: string) {
    if (!window.confirm('Test o‘chirilsinmi?')) return;
    try { await readJson(await fetch(`/api/admin/tests/${id}`, { method: 'DELETE' })); await load(); } catch (err) { setMessage(err instanceof Error ? err.message : 'Xatolik.'); setError(true); }
  }

  return <div className="admin-app">
    <div className="tab-bar admin-tabs">{tabs.map((item) => <button type="button" key={item.id} className={tab === item.id ? 'tab tab--active' : 'tab'} onClick={() => setTab(item.id)}>{item.label}</button>)}</div>
    {message && <div className={error ? 'form-message form-message--error' : 'form-message form-message--success'}>{message}</div>}
    {loading && !overview ? <div className="empty-state"><div className="spinner" /><p>Yuklanmoqda…</p></div> : null}

    {tab === 'overview' && overview && <div className="admin-overview"><div className="stats-grid">
      <article className="stat-card"><span>👥</span><div><b>{overview.total_users}</b><small>Foydalanuvchi</small></div></article><article className="stat-card"><span>🔥</span><div><b>{overview.active_learners}</b><small>Faol o‘quvchi</small></div></article><article className="stat-card"><span>✓</span><div><b>{overview.completed_lessons}</b><small>Tugallangan dars</small></div></article><article className="stat-card"><span>🧾</span><div><b>{overview.pending_orders}</b><small>Kutilayotgan buyurtma</small></div></article>
    </div><div className="admin-summary-grid"><section className="panel"><h2>Faollik</h2><div className="profile-row"><span>Jami test urinishi</span><b>{overview.total_attempts}</b></div><div className="profile-row"><span>Faol o‘quvchilar ulushi</span><b>{overview.total_users ? Math.round(overview.active_learners / overview.total_users * 100) : 0}%</b></div><div className="profile-row"><span>Jami buyurtma</span><b>{overview.total_orders}</b></div></section><section className="panel"><h2>To‘lov holati</h2><div className="profile-row"><span>Tasdiqlangan summa</span><b>{formatPrice(overview.confirmed_revenue)}</b></div><div className="profile-row"><span>Kutilayotgan</span><b>{overview.pending_orders} ta</b></div><div className="sidebar-note">Buyurtmani tasdiqlash yoki rad etish uchun «Buyurtmalar» bo‘limiga o‘ting.</div></section></div></div>}

    {tab === 'users' && <section className="panel admin-table-panel"><div className="admin-toolbar"><input className="search-input" value={search} onChange={(event) => setSearch(event.target.value)} placeholder="Ism, telefon yoki Telegram ID qidirish…" /><select value={userFilter} onChange={(event) => setUserFilter(event.target.value)}><option value="all">Barcha foydalanuvchilar</option><option value="active">Faol o‘quvchilar</option><option value="new">Yangi / hali o‘qimagani</option><option value="blocked">Bloklangan</option><option value="admin">Adminlar</option><option value="teacher">O‘qituvchilar</option></select><a className="button button--ghost button--small" href="/api/admin/export/users.csv">CSV eksport ↓</a></div><div className="admin-table-wrap"><table className="admin-table"><thead><tr><th>Foydalanuvchi</th><th>Aloqa</th><th>Rol</th><th>Urinish</th><th>Tugallangan</th><th>Mastery</th><th>Holat</th></tr></thead><tbody>{visibleUsers.map((user) => <tr key={user.id}><td><b>{user.full_name}</b><small>ID {user.telegram_id}</small></td><td>{user.phone || '—'}</td><td><select className="admin-inline-select" value={user.role} disabled={user.id === me?.id || user.role === 'superadmin'} onChange={(event) => updateUser(user.id, { role: event.target.value })}><option value="student">O‘quvchi</option><option value="teacher">O‘qituvchi</option><option value="admin">Admin</option></select></td><td>{user.attempts}</td><td>{user.completed}</td><td><b className="text-purple">{user.mastery}%</b></td><td><button type="button" className={`btn ${user.is_blocked ? 'btn-mint' : 'btn-red'} btn-sm`} disabled={user.id === me?.id || user.role === 'superadmin'} onClick={() => updateUser(user.id, { is_blocked: !user.is_blocked })}>{user.is_blocked ? 'Blokdan chiqarish' : 'Bloklash'}</button></td></tr>)}</tbody></table></div>{visibleUsers.length === 0 && <div className="empty-state empty-state--small"><p>Foydalanuvchi topilmadi.</p></div>}</section>}

    {tab === 'orders' && <section className="panel admin-table-panel"><div className="admin-order-list">{orders.map((order) => <article className="admin-order" key={order.id}><div><span className={`order-status order-status--${order.status}`}>{statusNames[order.status] || order.status}</span><h3>{order.item_title}</h3><p>{order.full_name} · {order.phone || 'Telefon yo‘q'} · {new Date(order.created_at).toLocaleString('uz-UZ')}</p>{order.note && <small>Izoh: {order.note}</small>}</div><div className="admin-order__actions"><b>{formatPrice(order.amount)}</b>{order.status === 'pending' && <><button type="button" className="button button--dark button--small" onClick={() => updateOrder(order.id, 'confirmed')}>Tasdiqlash</button><button type="button" className="button button--ghost button--small" onClick={() => updateOrder(order.id, 'rejected')}>Rad etish</button></>}</div></article>)}</div>{orders.length === 0 && <div className="empty-state empty-state--small"><p>Hali buyurtma yo‘q.</p></div>}</section>}

    {tab === 'content' && state && <div className="admin-content-grid">
      <section className="panel"><h2>Yangi fan qo‘shish</h2><form className="form-stack" onSubmit={createSubject}><label>Fan nomi<input required value={subjectForm.name} onChange={(event) => setSubjectForm({ ...subjectForm, name: event.target.value })} /></label><label>Qisqacha mazmun<textarea value={subjectForm.description} onChange={(event) => setSubjectForm({ ...subjectForm, description: event.target.value })} /></label><div className="form-two"><label>Icon<input value={subjectForm.icon} onChange={(event) => setSubjectForm({ ...subjectForm, icon: event.target.value })} /></label><label>Accent<input type="color" value={subjectForm.accent} onChange={(event) => setSubjectForm({ ...subjectForm, accent: event.target.value })} /></label></div><button className="btn btn-mint" type="submit">+ Fan qo‘shish</button></form><h3 style={{ marginTop: 24 }}>Qo‘shimcha fanlar</h3>{state.custom_subjects.map((subject) => <div className="admin-list-row" key={subject.slug}><span>{subject.emoji} {subject.title}</span><button type="button" className="btn btn-red btn-sm" onClick={() => deleteSubject(subject.slug)}>O‘chirish</button></div>)}{!state.custom_subjects.length && <p className="muted">Hozircha qo‘shimcha fan yo‘q.</p>}</section>
      <section className="panel"><h2>Yangi kitob qo‘shish</h2><form className="form-stack" onSubmit={createBook}><label>Kitob nomi<input required value={bookForm.title} onChange={(event) => setBookForm({ ...bookForm, title: event.target.value })} /></label><label>Narx (so‘m)<input required type="number" min="0" value={bookForm.price} onChange={(event) => setBookForm({ ...bookForm, price: Number(event.target.value) })} /></label><label>Tavsif<textarea value={bookForm.desc} onChange={(event) => setBookForm({ ...bookForm, desc: event.target.value })} /></label><div className="form-two"><label>Icon<input value={bookForm.emoji} onChange={(event) => setBookForm({ ...bookForm, emoji: event.target.value })} /></label><label>Rang<select value={bookForm.color} onChange={(event) => setBookForm({ ...bookForm, color: event.target.value })}><option value="purple">Binafsha</option><option value="green">Yashil</option><option value="blue">Ko‘k</option><option value="mint">Mint</option><option value="peach">Sariq</option></select></label></div><button className="btn btn-mint" type="submit">+ Kitob qo‘shish</button></form><h3 style={{ marginTop: 24 }}>Qo‘shimcha kitoblar</h3>{state.custom_books.map((book) => <div className="admin-list-row" key={book.slug}><span>{book.emoji} {book.title} · {formatPrice(book.price)}</span><button type="button" className="btn btn-red btn-sm" onClick={() => deleteBook(book.slug)}>O‘chirish</button></div>)}{!state.custom_books.length && <p className="muted">Hozircha qo‘shimcha kitob yo‘q.</p>}</section>
      <section className="panel admin-content-wide">{companyForm && <><h2>O‘quv markaz ma’lumotlari</h2><form className="form-stack" onSubmit={saveCompany}><div className="form-two"><label>Markaz nomi<input value={companyForm.title} onChange={(event) => setCompanyForm({ ...companyForm, title: event.target.value })} /></label><label>Telefon<input value={companyForm.phone} onChange={(event) => setCompanyForm({ ...companyForm, phone: event.target.value })} /></label></div><div className="form-two"><label>Asoschi<input value={companyForm.founder} onChange={(event) => setCompanyForm({ ...companyForm, founder: event.target.value })} /></label><label>Direktor<input value={companyForm.director} onChange={(event) => setCompanyForm({ ...companyForm, director: event.target.value })} /></label></div><label>Markaz haqida<textarea rows={3} value={companyForm.about} onChange={(event) => setCompanyForm({ ...companyForm, about: event.target.value })} /></label><div className="form-two"><label>Jamoa<input value={companyForm.team} onChange={(event) => setCompanyForm({ ...companyForm, team: event.target.value })} /></label><label>Hamkorlar<input value={companyForm.partners} onChange={(event) => setCompanyForm({ ...companyForm, partners: event.target.value })} /></label></div><label>Baholash tartibi<textarea rows={2} value={companyForm.terms} onChange={(event) => setCompanyForm({ ...companyForm, terms: event.target.value })} /></label><button className="btn btn-mint" type="submit">✓ Ma’lumotlarni saqlash</button></form></>}</section>
    </div>}

    {tab === 'tests' && <section className="panel admin-table-panel"><div className="panel-heading"><h2>Yuklangan testlar</h2><a className="button button--dark button--small" href="/ofis">+ Test import qilish</a></div><div className="admin-table-wrap"><table className="admin-table"><thead><tr><th>Test</th><th>Bo‘lim</th><th>Savol / vaqt</th><th>Holat</th><th>Amallar</th></tr></thead><tbody>{tests.map((test) => <tr key={test.id}><td><b>{test.name}</b><small>{test.id}</small></td><td>{test.section}</td><td>{test.total_questions} / {test.total_minutes} daq</td><td><span className={`order-status ${test.status === 'approved' && !test.hidden ? 'order-status--confirmed' : test.status === 'rejected' ? 'order-status--rejected' : 'order-status--pending'}`}>{test.hidden ? 'Yashirin' : testStatusNames[test.status] || test.status}</span></td><td><div className="admin-row-actions">{test.status !== 'approved' && <button type="button" className="btn btn-mint btn-sm" onClick={() => updateTest(test.id, { status: 'approved', hidden: false })}>Tasdiqlash</button>}<button type="button" className="btn btn-out btn-sm" onClick={() => updateTest(test.id, { hidden: !test.hidden })}>{test.hidden ? 'Ko‘rsatish' : 'Yashirish'}</button><button type="button" className="btn btn-red btn-sm" onClick={() => deleteTest(test.id)}>O‘chirish</button></div></td></tr>)}</tbody></table></div>{!tests.length && <div className="empty-state empty-state--small"><p>Hali test yuklanmagan.</p></div>}</section>}

    {tab === 'design' && state && adForm && <div className="admin-design-grid"><section className="panel"><div className="panel-heading"><h2>Umumiy dizayn</h2><button type="button" className="btn btn-purple" onClick={() => setDrawer(true)}>🎨 Dizayn drawerini ochish</button></div><div className="design-swatch-row"><span style={{ background: state.design.navy }} /><span style={{ background: state.design.mint }} /><span style={{ background: state.design.green }} /><span style={{ background: state.design.purple }} /><span style={{ background: state.design.bg }} /></div><div className="profile-row"><span>Asosiy rang</span><b>{state.design.navy}</b></div><div className="profile-row"><span>Mint</span><b>{state.design.mint}</b></div><div className="profile-row"><span>Karta burchagi</span><b>{state.design.radius}px</b></div><div className="profile-row"><span>Shrift</span><b>{state.design.font}</b></div></section><section className="panel"><h2>Bosh sahifa reklamasi</h2><form className="form-stack" onSubmit={saveAd}><label className="checkbox-label"><input type="checkbox" checked={adForm.enabled} onChange={(event) => setAdForm({ ...adForm, enabled: event.target.checked })} /> Reklamani ko‘rsatish</label><label>Tag<input value={adForm.tag} onChange={(event) => setAdForm({ ...adForm, tag: event.target.value })} /></label><label>Sarlavha<input value={adForm.title} onChange={(event) => setAdForm({ ...adForm, title: event.target.value })} /></label><label>Matn<textarea rows={3} value={adForm.text} onChange={(event) => setAdForm({ ...adForm, text: event.target.value })} /></label><div className="form-two"><label>Tugma matni<input value={adForm.button_text} onChange={(event) => setAdForm({ ...adForm, button_text: event.target.value })} /></label><label>Tugma havolasi<input value={adForm.button_url} onChange={(event) => setAdForm({ ...adForm, button_url: event.target.value })} /></label></div><div className="form-two"><label>Rasm<input type="file" accept="image/png,image/jpeg,image/webp" onChange={(event) => uploadAdMedia(event, 'image_key')} /></label><label>Video<input type="file" accept="video/mp4,video/webm" onChange={(event) => uploadAdMedia(event, 'video_key')} /></label></div>{adForm.image_key && <div className="admin-media-preview"><img src={`/api/media/${adForm.image_key}`} alt="Reklama rasmi" /><button type="button" className="btn btn-red btn-sm" onClick={() => setAdForm({ ...adForm, image_key: null })}>Rasmni olib tashlash</button></div>}<button className="btn btn-mint" type="submit">✓ Reklamani saqlash</button></form></section></div>}

    {tab === 'activity' && <section className="panel"><h2>Oxirgi 100 ta amal</h2><div className="activity-list admin-action-list">{actions.map((action) => <div key={action.id}><span>🛡</span><p><b>{action.action}</b><small>{new Date(action.created_at).toLocaleString('uz-UZ')} · {JSON.stringify(action.detail)}</small></p></div>)}{!actions.length && <p className="muted">Hali amal yozuvi yo‘q.</p>}</div></section>}

    {drawer && state && <DesignDrawer initial={state.design} onClose={() => setDrawer(false)} onSaved={() => { void load(); }} />}
  </div>;
}
