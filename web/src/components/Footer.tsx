import Link from 'next/link';
import { Logo } from './Logo';

export function Footer() {
  return (
    <footer className="site-footer">
      <div className="container footer__grid">
        <div><Logo /><p>Bilim, intizom va yuqori natija sari<br />yagona zamonaviy ta’lim platformasi.</p></div>
        <div><b>Platforma</b><Link href="/sat">SAT bo‘limi</Link><Link href="/kurslar">Fanlar va kurslar</Link><Link href="/imtihon">Real Test Exam</Link><Link href="/kutubxona">Kutubxona</Link></div>
        <div><b>O‘quvchi</b><Link href="/kabinet">Shaxsiy kabinet</Link><Link href="/vocabulary">Vocabulary</Link><Link href="/malumot">Ma’lumot markazi</Link><Link href="/#bepul">Bepul boshlash</Link></div>
        <div><b>Aloqa</b><a href="https://t.me/ziyona_bot" target="_blank" rel="noreferrer">Aqldor bot ↗</a><a href="tel:+998771567805">+998 77 156 78 05</a><span>Ismoilov Abdurahmon</span><span>O‘zbekiston · online</span></div>
      </div>
      <div className="container footer__bottom">© {new Date().getFullYear()} Aqldor. Bilim — har kun bir qadam. · Saytda alohida parol yo‘q.</div>
    </footer>
  );
}
