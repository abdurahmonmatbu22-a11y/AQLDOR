'use client';

import { useEffect, useState } from 'react';
import { useRouter } from 'next/navigation';
import { Logo } from '@/components/Logo';

export default function TelegramAuthPage() {
  const router = useRouter();
  const [error, setError] = useState('');

  useEffect(() => {
    const token = new URLSearchParams(window.location.search).get('token');
    if (!token) { setError('Kirish havolasi to‘liq emas. Telegram botdan yangi havola oling.'); return; }
    let active = true;
    async function exchange() {
      try {
        const response = await fetch('/api/auth/exchange', {
          method: 'POST', headers: { 'Content-Type': 'application/json' },
          body: JSON.stringify({ token }), credentials: 'same-origin',
        });
        const data = await response.json();
        if (!response.ok) throw new Error(data.detail || 'Kirishni tasdiqlab bo‘lmadi.');
        if (active) { window.history.replaceState(null, '', '/kabinet'); router.replace('/kabinet'); router.refresh(); }
      } catch (err) {
        if (active) setError(err instanceof Error ? err.message : 'Kutilmagan xato yuz berdi.');
      }
    }
    exchange();
    return () => { active = false; };
  }, [router]);

  return <main className="auth-page"><section className="auth-card"><Logo /><h1>{error ? 'Havolani ishlatib bo‘lmadi' : 'Xavfsiz kirish'}</h1>{error ? <><div className="auth-error">{error}</div><p>Tokenni ulashmang. Aqldor bot orqali yangi havola olishingiz mumkin.</p><a className="button button--dark" href="https://t.me/ziyona_bot" target="_blank" rel="noreferrer">Botga qaytish ↗</a></> : <><div className="spinner" /><p>Telegram hisobingiz tekshirilmoqda. Sahifani yopmang.</p></>}</section></main>;
}
