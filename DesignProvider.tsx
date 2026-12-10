'use client';

import { createContext, ReactNode, useCallback, useContext, useEffect, useMemo, useState } from 'react';

export type Design = {
  navy: string;
  mint: string;
  green: string;
  purple: string;
  bg: string;
  card: string;
  radius: number;
  font: string;
  background_type: 'gradient' | 'image' | 'solid';
  background_image: string | null;
};

type DesignContextValue = { design: Design; setDesign: (design: Design) => void; refresh: () => Promise<void> };
const DesignContext = createContext<DesignContextValue | null>(null);

const defaults: Design = { navy: '#132238', mint: '#4ce093', green: '#159a58', purple: '#7c3aed', bg: '#f5f9f7', card: '#ffffff', radius: 20, font: 'Inter', background_type: 'gradient', background_image: null };

export function DesignProvider({ children }: { children: ReactNode }) {
  const [design, setDesign] = useState<Design>(defaults);

  const refresh = useCallback(async () => {
    try {
      const response = await fetch('/api/platform', { cache: 'no-store' });
      if (!response.ok) return;
      const data = await response.json();
      if (data.design) setDesign({ ...defaults, ...data.design });
    } catch { /* default design remains usable offline */ }
  }, []);

  useEffect(() => { void refresh(); }, [refresh]);

  useEffect(() => {
    const root = document.documentElement;
    root.style.setProperty('--ink', design.navy);
    root.style.setProperty('--mint', design.mint);
    root.style.setProperty('--green', design.green);
    root.style.setProperty('--purple', design.purple);
    root.style.setProperty('--bg', design.bg);
    root.style.setProperty('--soft', design.bg);
    root.style.setProperty('--card-solid', design.card);
    root.style.setProperty('--radius', `${design.radius}px`);
    root.style.setProperty('--font-body', design.font);
    root.style.setProperty('--font-head', design.font);
    root.style.fontFamily = `${design.font}, Inter, ui-sans-serif, system-ui, sans-serif`;
    document.body.style.backgroundColor = design.bg;
    if (design.background_type === 'image' && design.background_image) {
      document.body.style.backgroundImage = `linear-gradient(rgba(245,249,247,.86),rgba(245,249,247,.94)),url('/api/media/${design.background_image}')`;
      document.body.style.backgroundSize = 'cover';
      document.body.style.backgroundPosition = 'center';
      document.body.style.backgroundAttachment = 'fixed';
    } else {
      document.body.style.backgroundImage = design.background_type === 'gradient'
        ? `radial-gradient(circle at 8% 4%, ${design.mint}22, transparent 32%),radial-gradient(circle at 92% 12%, ${design.purple}12, transparentparent 34%)`.replace('transparentparent', 'transparent')
        : 'none';
      document.body.style.backgroundSize = 'auto';
      document.body.style.backgroundPosition = 'center';
      document.body.style.backgroundAttachment = 'scroll';
    }
  }, [design]);

  const value = useMemo(() => ({ design, setDesign, refresh }), [design, refresh]);
  return <DesignContext.Provider value={value}>{children}</DesignContext.Provider>;
}

export function useDesign() {
  const context = useContext(DesignContext);
  if (!context) throw new Error('useDesign must be used inside DesignProvider');
  return context;
}
