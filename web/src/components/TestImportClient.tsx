'use client';

import { FormEvent, useCallback, useEffect, useState } from 'react';
import type { PublicSubject, PublicTest } from '@/lib/platform';
import { extractTestFileText } from '@/lib/test-import';

type RawModule = { name: string; minutes: number; raw: string };
type Preview = { valid: boolean; errors: string[]; test?: { id: string; name: string; section: string; subject_slug: string; modules: { name: string; minutes: number; questions: { q: string; options: string[]; answer: number; explanation: string }[] }[] } };

const sample = `1. 2x + 4 = 14 bo‘lsa, x nechaga teng?
A) 3
B) 4
+C) 5
D) 6

2. 50 ning 20% i nechaga teng?
+A) 10
B) 15
C) 20
D) 25`;

function defaultModules(section: string, count: number): RawModule[] {
  return Array.from({ length: count }, (_, index) => ({
    name: section === 'Real Test Exam' ? ['1-modul · RW', '2-modul · RW', '3-modul · Math', '4-modul · Math'][index] : `${index + 1}-modul`,
    minutes: section === 'Real Test Exam' ? [32, 32, 35, 35][index] : section === 'SAT Math' ? 35 : 20,
    raw: '',
  }));
}

export function TestImportClient({ subjects, role }: { subjects: PublicSubject[]; role: string }) {
  const [name, setName] = useState('');
  const [section, setSection] = useState('SAT Math');
  const [subjectSlug, setSubjectSlug] = useState('');
  const [moduleCount, setModuleCount] = useState(2);
  const [modules, setModules] = useState<RawModule[]>(defaultModules('SAT Math', 2));
  const [preview, setPreview] = useState<Preview | null>(null);
  const [tests, setTests] = useState<PublicTest[]>([]);
  const [loading, setLoading] = useState(false);
  const [message, setMessage] = useState('');
  const [error, setError] = useState(false);

  const loadTests = useCallback(async () => {
    try { const response = await fetch('/api/admin/tests', { cache: 'no-store' }); const data = await response.json(); if (response.ok) setTests(data.items); } catch { /* ignored */ }
  }, []);
  useEffect(() => { void loadTests(); }, [loadTests]);

  const changeSection = (value: string) => {
    setSection(value); setSubjectSlug(value.startsWith('subject:') ? value.slice(8) : '');
    const count = value === 'Real Test Exam' ? 4 : value === 'SAT Math' || value === 'SAT Vocabulary' ? 2 : 1;
    setModuleCount(count); setModules(defaultModules(value, count)); setPreview(null);
  };

  const changeCount = (count: number) => { setModuleCount(count); setModules((current) => Array.from({ length: count }, (_, index) => current[index] || { name: `${index + 1}-modul`, minutes: 20, raw: '' })); setPreview(null); };

  const updateModule = (index: number, patch: Partial<RawModule>) => { setModules((current) => current.map((module, moduleIndex) => moduleIndex === index ? { ...module, ...patch } : module)); setPreview(null); };

  async function analyze(event: FormEvent) {
    event.preventDefault(); setLoading(true); setMessage(''); setError(false); setPreview(null);
    try {
      const response = await fetch('/api/admin/tests/preview', { method: 'POST', headers: { 'Content-Type': 'application/json' }, body: JSON.stringify({ name, section: subjectSlug ? subjects.find((item) => item.slug === subjectSlug)?.title || section : section, subject_slug: subjectSlug, modules }) });
      const data = await response.json();
      if (!response.ok) throw new Error(data.detail || 'Tahlil qilinmadi.');
      setPreview(data);
      if (!data.valid) { setMessage(`${data.errors.length} ta xato topildi.`); setError(true); }
    } catch (err) { setMessage(err instanceof Error ? err.message : 'Xatolik.'); setError(true); }
    finally { setLoading(false); }
  }

  async function publish() {
    if (!preview?.valid || !preview.test) return;
    setLoading(true); setMessage(''); setError(false);
    try {
      const response = await fetch('/api/admin/tests', { method: 'POST', headers: { 'Content-Type': 'application/json' }, body: JSON.stringify({ ...preview.test, section: subjectSlug ? subjects.find((item) => item.slug === subjectSlug)?.title || section : section, subject_slug: subjectSlug }) });
      const data = await response.json(); if (!response.ok) throw new Error(data.detail || 'Test saqlanmadi.');
      setMessage(role === 'teacher' ? 'Test saqlandi va admin tasdig‘ini kutilmoqda.' : 'Test tasdiqlanib, saytga joylandi.'); setError(false);
      setName(''); setModules(defaultModules(section, moduleCount)); setPreview(null); await loadTests();
    } catch (err) { setMessage(err instanceof Error ? err.message : 'Xatolik.'); setError(true); }
    finally { setLoading(false); }
  }

  async function readFile(file: File, index: number) {
    if (!/\.(txt|md|json|docx|pdf)$/i.test(file.name)) { setMessage('TXT, MD, DOCX, PDF yoki JSON fayl tanlang yoki matnni qo‘lda joylang.'); setError(true); return; }
    if (file.name.toLowerCase().endsWith('.json')) {
      try {
        const parsed = JSON.parse(await file.text());
        const rawModules = Array.isArray(parsed) ? parsed : parsed.modules;
        if (!Array.isArray(rawModules)) throw new Error();
        const converted = rawModules.slice(0, 4).map((module: { name?: string; minutes?: number; raw?: string; questions?: { q: string; options: string[]; answer: number }[] }, moduleIndex: number) => ({
          name: module.name || `${moduleIndex + 1}-modul`, minutes: module.minutes || 20,
          raw: module.raw || (module.questions || []).map((question) => `${question.q}\n${question.options.map((option, optionIndex) => `${optionIndex === question.answer ? '+' : ''}${String.fromCharCode(65 + optionIndex)}) ${option}`).join('\n')}`).join('\n\n'),
        }));
        setModuleCount(converted.length); setModules(converted); setPreview(null); setMessage('Fayldan modullar yuklandi.'); setError(false); return;
      } catch { setMessage('JSON formati noto‘g‘ri.'); setError(true); return; }
    }
    try { updateModule(index, { raw: await extractTestFileText(file) }); setMessage(`${file.name} faylidan matn yuklandi.`); setError(false); }
    catch (err) { setMessage(err instanceof Error ? err.message : 'Faylni o‘qib bo‘lmadi.'); setError(true); }
  }

  return <div className="office-app">
    <div className="office-grid">
      <section className="panel"><h2>1. Test ma’lumotlari</h2><form className="form-stack" onSubmit={analyze}>
        <label>Test nomi<input required value={name} onChange={(event) => setName(event.target.value)} placeholder="Masalan: SAT Math — Algebra Test 02" /></label>
        <label>Fan / bo‘lim<select value={section} onChange={(event) => changeSection(event.target.value)}><optgroup label="SAT"><option>SAT Math</option><option>SAT Vocabulary</option><option>Real Test Exam</option></optgroup><optgroup label="Fanlar">{subjects.filter((subject) => !['sat', 'library'].includes(subject.slug)).map((subject) => <option key={subject.slug} value={`subject:${subject.slug}`}>{subject.emoji} {subject.title}</option>)}</optgroup></select></label>
        <label>Modullar soni<select value={moduleCount} onChange={(event) => changeCount(Number(event.target.value))}><option value={1}>1 ta modul</option><option value={2}>2 ta modul</option><option value={4}>4 ta modul</option></select></label>
        <div className="office-modules">{modules.map((module, index) => <article className="office-module" key={index}><div className="office-module__head"><b>{index + 1}-modul</b><label>Vaqt (daq)<input type="number" min={1} max={180} value={module.minutes} onChange={(event) => updateModule(index, { minutes: Number(event.target.value) })} /></label></div>{moduleCount > 1 && <input value={module.name} onChange={(event) => updateModule(index, { name: event.target.value })} placeholder="Modul nomi" />}<textarea rows={7} value={module.raw} onChange={(event) => updateModule(index, { raw: event.target.value })} placeholder={`1. Savol matni…\nA) variant\n+B) to‘g‘ri javob\nC) variant\nD) variant`} /><label className="office-file">TXT / MD / DOCX / PDF / JSON fayl yuklash<input type="file" accept=".txt,.md,.json,.docx,.pdf" onChange={(event) => { const file = event.target.files?.[0]; if (file) void readFile(file, index); }} /></label></article>)}</div>
        <div className="office-actions"><button className="btn btn-mint" type="submit" disabled={loading}>{loading ? 'Tahlilinmoqda…' : '🔍 Tahlil qilish va oldindan ko‘rish'}</button><button className="btn btn-out" type="button" onClick={() => { setName(`${section} Test`); setModules((current) => current.map((module, index) => ({ ...module, raw: sample.replaceAll('2x + 4 = 14', `2x + ${index + 4} = ${index + 14}`).replace('+C) 5', `+C) ${index + 5}`).replace('50 ning', `${(index + 1) * 50} ning`).replace('+A) 10', `+A) ${(index + 1) * 10}`) }))); setPreview(null); }}>📄 Namuna to‘ldirish</button></div>
      </form></section>
      <section className="panel"><h2>2. Oldindan ko‘rish va tasdiqlash</h2>{!preview && <div className="empty-state empty-state--small"><p>To‘g‘ri javob oldiga «+» qo‘ying. Masalan: <b>+C) 5</b>. Keyin «Tahlil qilish» ni bosing.</p></div>}{preview && !preview.valid && <div className="form-message form-message--error"><b>Xatolar topildi:</b><ul>{preview.errors.map((item, index) => <li key={index}>{item}</li>)}</ul></div>}{preview?.valid && preview.test && <div className="test-preview"><div className="form-message form-message--success">✓ Tayyor: {preview.test.modules.length} modul, {preview.test.modules.reduce((sum, module) => sum + module.questions.length, 0)} savol.</div>{preview.test.modules.map((module, moduleIndex) => <div className="test-preview__module" key={moduleIndex}><h3>{module.name} · {module.minutes} daqiqa</h3>{module.questions.map((question, questionIndex) => <div className="test-preview__question" key={questionIndex}><b>{questionIndex + 1}. {question.q}</b><span>✓ {String.fromCharCode(65 + question.answer)}) {question.options[question.answer]}</span></div>)}</div>)}<button type="button" className="btn btn-purple" disabled={loading} onClick={publish}>{role === 'teacher' ? 'Admin tasdig‘iga yuborish' : '✓ Tasdiqlash va saytga joylash'}</button></div>}</section>
    </div>
    {message && <div className={error ? 'form-message form-message--error' : 'form-message form-message--success'}>{message}</div>}
    <section className="panel" style={{ marginTop: 22 }}><h2>Yuklangan testlar</h2><div className="admin-table-wrap"><table className="admin-table"><thead><tr><th>Test</th><th>Bo‘lim</th><th>Savol / vaqt</th><th>Holat</th></tr></thead><tbody>{tests.map((test) => <tr key={test.id}><td><b>{test.name}</b><small>{test.id}</small></td><td>{test.section}</td><td>{test.total_questions} / {test.total_minutes} daq</td><td>{test.hidden ? 'Yashirin' : test.status === 'approved' ? 'Faol' : test.status === 'rejected' ? 'Rad etilgan' : 'Kutilmoqda'}</td></tr>)}</tbody></table></div>{!tests.length && <p className="muted">Hali test yuklanmagan.</p>}</section>
  </div>;
}
