import type { Metadata } from 'next';
import './globals.css';
import { DesignProvider } from '@/components/DesignProvider';

export const metadata: Metadata = {
  title: { default: 'Aqldor — tizimli o‘sish', template: '%s · Aqldor' },
  description: 'Sodda tushuncha, aniq natija, tizimli o‘sish. SAT, matematika, ingliz va rus tili bo‘yicha zamonaviy ta’lim platformasi.',
  referrer: 'no-referrer',
};

export default function RootLayout({ children }: Readonly<{ children: React.ReactNode }>) {
  return (
    <html lang="uz">
      <body><DesignProvider>{children}</DesignProvider></body>
    </html>
  );
}
