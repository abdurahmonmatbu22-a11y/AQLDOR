'use client';

import { ChangeEvent, useEffect, useState } from 'react';
import { Design, useDesign } from './DesignProvider';

const presets = [
  { name: 'Aqldor Classic', navy: '#132238', mint: '#4ce093', green: '#159a58', purple: '#7c3aed', bg: '#f5f9f7', card: '#ffffff', radius: 20, font: 'Inter' },
  { name: 'Deep Ocean', navy: '#0b1f33', mint: '#5eead4', green: '#0f766e', purple: '#6d28d9', bg: '#f0fdfa', card: '#ffffff', radius: 16, font: 'Inter' },
  { name: 'Royal Study', navy: '#1e1b4b', mint: '#86efac', green: '#15803d', purple: '#7e22ce', bg: '#faf5ff', card: '#ffffff', radius: 24, font: 'Inter' },
];

export function DesignDrawer({ initial, onClose, onSaved }: { initial: Design; onClose: () => void; onSaved: () => void }) {
  const { setDesign } = useDesign();
  const [draft, setDraft] = useState<Design>(initial);
  const [saving, setSaving] = useState(false);
  const [message, setMessage] = useState('');

  useEffect(() => { setDesign(draft); }, [draft, setDesign]);

  const update = <K extends keyof Design>(key: K, value: Design[K]) => setDraft((current) => ({ ...current, [key]: value }));

  async function save() {
    setSaving(true); setMessage('');
    try {
      const response = await fetch('/api/admin/design', { method: 'PUT', headers: { 'Content-Type': 'application/json' }, body: JSON.stringify(draft) });
      const data = await response.json();
      if (!response.ok) throw new Error(data.detail || 'Dizayn saqlanmadi.');
      setDesign(data.design); setDraft(data.design); setMessage('Dizayn saqlandi.'); onSaved();
    } catch (error) { setMessage(error instanceof Error ? error.message : 'Xatolik yuz berdi.'); }
    finally { setSaving(false); }
  }

  async function uploadBackground(event: ChangeEvent<HTMLInputElement>) {
    const file = event.target.files?.[0];
    if (!file) return;
    if (!file.type.startsWith('image/') || file.size > 5 * 1024 * 1024) { setMessage('Rasm 5 MB dan oshmasligi kerak.'); return; }
    const reader = new FileReader();
    reader.onload = async () => {
      try {
        const response = await fetch('/api/admin/media', { method: 'POST', headers: { 'Content-Type': 'application/json' }, body: JSON.stringify({ data_url: reader.result }) });
        const data = await response.json();
        if (!response.ok) throw new Error(data.detail || 'Rasm yuklanmadi.');
        setDraft((current) => ({ ...current, background_type: 'image', background_image: data.key }));
        setMessage('Fon rasmi yuklandi. Saqlashni bosing.');
      } catch (error) { setMessage(error instanceof Error ? error.message : 'Xatolik yuz berdi.'); }
    };
    reader.readAsDataURL(file);
  }

  function exportDesign() {
    const blob = new Blob([JSON.stringify(draft, null, 2)], { type: 'application/json' });
    const url = URL.createObjectURL(blob); const anchor = document.createElement('a');
    anchor.href = url; anchor.download = 'aqldor-design.json'; anchor.click(); URL.revokeObjectURL(url);
  }

  async function importDesign(event: ChangeEvent<HTMLInputElement>) {
    const file = event.target.files?.[0];
    if (!file) return;
    try { const parsed = JSON.parse(await file.text()); setDraft({ ...initial, ...parsed }); setMessage('Dizayn fayldan yuklandi. Saqlashni bosing.'); }
    catch { setMessage('Dizayn fayli o‘qilmadi.'); }
  }

  return <div className="design-drawer" role="dialog" aria-modal="true" aria-label="Dizayn boshqaruvi">
    <div className="design-drawer__head"><div><span className="eyebrow">ADMIN DRAWER</span><h2>Sayt dizayni</h2></div><button type="button" className="dd-x" onClick={onClose}>✕</button></div>
    <div className="design-drawer__body">
      <section className="dd-sec"><h3>Tezkor presetlar</h3><div className="dd-presets">{presets.map((preset) => <button type="button" key={preset.name} onClick={() => setDraft((current) => ({ ...current, ...preset }))}><span style={{ background: `linear-gradient(135deg,${preset.navy},${preset.mint})` }} />{preset.name}</button>)}</div></section>
      <section className="dd-sec"><h3>Ranglar</h3><div className="dd-color-grid">{([['navy', 'Asosiy rang'], ['mint', 'Mint'], ['green', 'Yashil'], ['purple', 'Binafsha'], ['bg', 'Fon'], ['card', 'Karta']] as [keyof Design, string][]).map(([key, label]) => <label key={key}><span>{label}</span><div><input type="color" value={String(draft[key])} onChange={(event) => update(key, event.target.value as never)} /><code>{String(draft[key])}</code></div></label>)}</div></section>
      <section className="dd-sec"><h3>Shakl va shrift</h3><label className="dd-row"><span>Karta burchagi: {draft.radius}px</span><input type="range" min="0" max="40" value={draft.radius} onChange={(event) => update('radius', Number(event.target.value))} /></label><label className="dd-row"><span>Shrift</span><select value={draft.font} onChange={(event) => update('font', event.target.value)}><option>Inter</option><option>Manrope</option><option>System</option><option>Georgia</option></select></label></section>
      <section className="dd-sec"><h3>Umumiy fon</h3><label className="dd-row"><span>Fon turi</span><select value={draft.background_type} onChange={(event) => update('background_type', event.target.value as Design['background_type'])}><option value="gradient">Gradient</option><option value="solid">Bir xil rang</option><option value="image" disabled={!draft.background_image}>Rasm</option></select></label><label className="dd-upload"><span>Fon rasmi yuklash (PNG/JPG/WEBP, max 5 MB)</span><input type="file" accept="image/png,image/jpeg,image/webp" onChange={uploadBackground} /></label>{draft.background_image && <button type="button" className="btn btn-red" onClick={() => setDraft((current) => ({ ...current, background_image: null, background_type: 'gradient' }))}>Rasmni olib tashlash</button>}</section>
      <section className="dd-sec"><h3>Fayl bilan almashish</h3><div className="dd-actions"><button type="button" className="btn btn-out" onClick={exportDesign}>Eksport ↓</button><label className="btn btn-out">Import ↑<input type="file" accept="application/json,.json" hidden onChange={importDesign} /></label></div></section>
      {message && <div className="form-message form-message--success">{message}</div>}
    </div>
    <div className="design-drawer__footer"><button type="button" className="btn btn-out" onClick={() => setDraft(initial)}>Qaytarish</button><button type="button" className="btn btn-mint" disabled={saving} onClick={save}>{saving ? 'Saqlanmoqda…' : '✓ Saqlash'}</button></div>
  </div>;
}
