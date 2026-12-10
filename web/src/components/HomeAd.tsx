'use client';

import { useEffect, useState } from 'react';
import type { Ad } from '@/lib/platform';

export function HomeAd() {
  const [ad, setAd] = useState<Ad | null>(null);
  useEffect(() => {
    fetch('/api/platform', { cache: 'no-store' }).then((response) => response.ok ? response.json() : null).then((data) => setAd(data?.ad || null)).catch(() => {});
  }, []);
  if (!ad?.enabled || (!ad.title && !ad.text && !ad.image_key && !ad.video_key)) return null;
  const hasMedia = Boolean(ad.image_key || ad.video_key);
  return (
    <section className="container home-ad-section">
      <div className={`ad-panel ${hasMedia ? '' : 'ad-panel--text'}`}>
        <div className="ad-top-bar"><span className="tag t-mint">{ad.tag || 'AQLDOR • E’LON'}</span><span className="ad-brand">AQLDOR</span></div>
        <div className="ad-split">
          {hasMedia && <div className="ad-media-col">{ad.video_key ? <video src={`/api/media/${ad.video_key}`} controls playsInline /> : <img src={`/api/media/${ad.image_key}`} alt="Aqldor e’loni" />}</div>}
          <div className="ad-text-col"><div className="ad-accent-line" />{ad.title && <h3>{ad.title}</h3>}{ad.text && <p>{ad.text}</p>}<div className="ad-footer-row"><span>Aqldor ta’lim platformasi · Rasmiy e’lon</span>{ad.button_text && ad.button_url && <a className="btn btn-mint" href={ad.button_url} target={ad.button_url.startsWith('http') ? '_blank' : undefined} rel="noreferrer">{ad.button_text} →</a>}</div></div>
        </div>
      </div>
    </section>
  );
}
