'use client';

import { FormEvent, useState } from 'react';
import { formatPrice } from '@/lib/content';

type Props = {
  itemType: 'book' | 'course';
  itemSlug: string;
  title: string;
  price: number;
  label?: string;
  className?: string;
};

export function OrderButton({ itemType, itemSlug, title, price, label = 'Buyurtma berish', className = 'button button--dark' }: Props) {
  const [open, setOpen] = useState(false);
  const [phone, setPhone] = useState('');
  const [note, setNote] = useState('');
  const [loading, setLoading] = useState(false);
  const [message, setMessage] = useState('');
  const [error, setError] = useState(false);

  async function submit(event: FormEvent) {
    event.preventDefault();
    setLoading(true);
    setMessage('');
    setError(false);
    try {
      const response = await fetch('/api/orders', {
        method: 'POST',
        headers: { 'Content-Type': 'application/json' },
        body: JSON.stringify({ item_type: itemType, item_slug: itemSlug, phone: phone || null, note: note || null }),
      });
      const data = await response.json();
      if (response.status === 401) {
        setMessage('Buyurtma berish uchun avval Telegram botdan kirish havolasini oling.');
        setError(true);
        return;
      }
      if (!response.ok) throw new Error(data.detail || 'Buyurtmani saqlab bo‘lmadi.');
      setMessage(data.message || 'Buyurtma qabul qilindi.');
      setPhone('');
      setNote('');
    } catch (err) {
      setMessage(err instanceof Error ? err.message : 'Xatolik yuz berdi. Qayta urinib ko‘ring.');
      setError(true);
    } finally {
      setLoading(false);
    }
  }

  return (
    <>
      <button type="button" className={className} onClick={() => { setOpen(true); setMessage(''); setError(false); }}>
        {label}
      </button>
      {open && (
        <div className="modal-backdrop" role="presentation" onMouseDown={(event) => { if (event.target === event.currentTarget) setOpen(false); }}>
          <section className="modal-card" role="dialog" aria-modal="true" aria-labelledby="order-title">
            <button className="modal-close" type="button" onClick={() => setOpen(false)} aria-label="Yopish">×</button>
            <span className="eyebrow">BUYURTMA</span>
            <h2 id="order-title">{title}</h2>
            <p className="modal-price">{formatPrice(price)}</p>
            <p className="modal-description">To‘lov hozircha admin tasdiqlash orqali. Buyurtmadan keyin siz bilan bog‘lanamiz.</p>
            <form onSubmit={submit} className="form-stack">
              <label>Telefon raqamingiz<input value={phone} onChange={(event) => setPhone(event.target.value)} placeholder="+998 90 123 45 67" inputMode="tel" /></label>
              <label>Izoh <span>(ixtiyoriy)</span><textarea value={note} onChange={(event) => setNote(event.target.value)} placeholder="Yetkazib berish yoki kurs haqida savolingiz" rows={3} maxLength={500} /></label>
              {message && <div className={error ? 'form-message form-message--error' : 'form-message form-message--success'}>{message}{error && <a href="https://t.me/ziyona_bot" target="_blank" rel="noreferrer"> Telegram botga o‘tish ↗</a>}</div>}
              <button className="button button--dark" type="submit" disabled={loading}>{loading ? 'Yuborilmoqda…' : 'Buyurtmani yuborish'}</button>
            </form>
          </section>
        </div>
      )}
    </>
  );
}
