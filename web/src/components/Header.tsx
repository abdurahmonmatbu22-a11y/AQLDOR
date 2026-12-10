'use client';

import Link from 'next/link';
import { usePathname } from 'next/navigation';
import { useState } from 'react';
import { Logo } from './Logo';

const links = [
  { href: '/', label: 'Bosh sahifa' },
  { href: '/sat', label: 'SAT' },
  { href: '/kurslar', label: 'Fanlar' },
  { href: '/imtihon', label: 'Imtihon' },
  { href: '/kutubxona', label: 'Kutubxona' },
  { href: '/malumot', label: 'Ma’lumot' },
];

export function Header() {
  const [open, setOpen] = useState(false);
  const pathname = usePathname();
  return (
    <header className="site-header">
      <div className="container header__inner">
        <Link href="/" aria-label="Aqldor bosh sahifa" onClick={() => setOpen(false)}><Logo /></Link>
        <nav className={`nav ${open ? 'nav--open' : ''}`} aria-label="Asosiy menyu">
          {links.map((link) => {
            const active = link.href === '/' ? pathname === '/' : pathname.startsWith(link.href);
            return <Link key={link.href} href={link.href} className={active ? 'nav__link nav__link--active' : 'nav__link'} onClick={() => setOpen(false)}>{link.label}</Link>;
          })}
        </nav>
        <div className="header__actions">
          <Link className="btn btn-mint header__telegram" href="/kabinet">👤 Kabinet</Link>
          <button type="button" className="menu-button" onClick={() => setOpen((value) => !value)} aria-label="Menyuni ochish" aria-expanded={open}>{open ? '×' : '☰'}</button>
        </div>
      </div>
    </header>
  );
}
