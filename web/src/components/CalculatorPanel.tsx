'use client';

import { FormEvent, useEffect, useRef, useState } from 'react';

type Mode = 'graph' | 'scientific' | 'offline';
type DesmosInstance = { destroy: () => void; resize: () => void };
type DesmosApi = { GraphingCalculator: (element: HTMLElement, options?: Record<string, unknown>) => DesmosInstance; ScientificCalculator: (element: HTMLElement, options?: Record<string, unknown>) => DesmosInstance };
declare global { interface Window { Desmos?: DesmosApi } }

const functions: Record<string, (value: number) => number> = {
  sin: (value) => Math.sin(value), cos: (value) => Math.cos(value), tan: (value) => Math.tan(value),
  sqrt: (value) => Math.sqrt(value), abs: (value) => Math.abs(value), ln: (value) => Math.log(value), log: (value) => Math.log10(value),
};

function evaluateExpression(expression: string, x = 0): number {
  const input = expression.replace(/×/g, '*').replace(/÷/g, '/').replace(/π/g, 'pi').replace(/√/g, 'sqrt').replace(/\s+/g, '').toLowerCase();
  let index = 0;
  const peek = () => input[index];
  const consume = () => input[index++];
  function primary(): number {
    if (peek() === '+' || peek() === '-') { const sign = consume(); const value = primary(); return sign === '-' ? -value : value; }
    if (peek() === '(') { consume(); const value = expressionPart(); if (consume() !== ')') throw new Error('Qavs yopilmagan'); return value; }
    if (/[0-9.]/.test(peek() || '')) { let value = ''; while (/[0-9.]/.test(peek() || '')) value += consume(); return Number(value); }
    if (/[a-z]/.test(peek() || '')) {
      let name = ''; while (/[a-z]/.test(peek() || '')) name += consume();
      if (name === 'pi') return Math.PI;
      if (name === 'e') return Math.E;
      if (name === 'x') return x;
      if (functions[name]) { if (consume() !== '(') throw new Error('Funksiya qavsi kerak'); const value = expressionPart(); if (consume() !== ')') throw new Error('Qavs yopilmagan'); return functions[name](value); }
      throw new Error('Noma’lum ifoda');
    }
    throw new Error('Ifoda noto‘g‘ri');
  }
  function power(): number { const value = primary(); if (peek() === '^') { consume(); return value ** power(); } return value; }
  function term(): number { let value = power(); while (peek() === '*' || peek() === '/') { const operator = consume(); const right = power(); value = operator === '*' ? value * right : value / right; } return value; }
  function expressionPart(): number { let value = term(); while (peek() === '+' || peek() === '-') { const operator = consume(); const right = term(); value = operator === '+' ? value + right : value - right; } return value; }
  const result = expressionPart();
  if (index < input.length) throw new Error('Ifoda noto‘g‘ri');
  if (!Number.isFinite(result)) throw new Error('Natija aniqlanmadi');
  return result;
}

export function CalculatorPanel({ onClose }: { onClose: () => void }) {
  const [mode, setMode] = useState<Mode>('graph');
  const [desmosReady, setDesmosReady] = useState(false);
  const [desmosError, setDesmosError] = useState(false);
  const [expression, setExpression] = useState('x^2 - 4');
  const [scientific, setScientific] = useState('');
  const [scientificResult, setScientificResult] = useState('= 0');
  const graphHost = useRef<HTMLDivElement>(null);
  const graphInstance = useRef<DesmosInstance | null>(null);
  const canvas = useRef<HTMLCanvasElement>(null);

  useEffect(() => {
    if (mode !== 'graph' || desmosReady || desmosError) return;
    let cancelled = false;
    const load = () => {
      if (cancelled) return;
      if (window.Desmos && graphHost.current) {
        try {
          graphInstance.current = window.Desmos.GraphingCalculator(graphHost.current, { keypad: true, settingsMenu: true, border: false });
          setDesmosReady(true);
        } catch { setDesmosError(true); setMode('offline'); }
      }
    };
    if (window.Desmos) { load(); return; }
    const script = document.createElement('script');
    script.src = 'https://www.desmos.com/api/v1.9/calculator.js?apiKey=dcb31709b452b1cf9dc26972add0fda6';
    script.async = true;
    script.onload = load;
    script.onerror = () => { if (!cancelled) { setDesmosError(true); setMode('offline'); } };
    document.head.appendChild(script);
    const timeout = window.setTimeout(() => { if (!cancelled && !window.Desmos) { setDesmosError(true); setMode('offline'); } }, 8000);
    return () => { cancelled = true; window.clearTimeout(timeout); script.remove(); };
  }, [mode, desmosReady, desmosError]);

  useEffect(() => () => { try { graphInstance.current?.destroy(); } catch { /* noop */ } }, []);

  useEffect(() => {
    if (mode !== 'offline' || !canvas.current) return;
    const element = canvas.current;
    const context = element.getContext('2d');
    if (!context) return;
    const width = element.width; const height = element.height;
    context.clearRect(0, 0, width, height);
    context.fillStyle = '#f8fcfa'; context.fillRect(0, 0, width, height);
    context.strokeStyle = 'rgba(19,34,56,.09)'; context.lineWidth = 1;
    for (let i = -10; i <= 10; i++) { const px = width / 2 + i / 10 * width / 2; context.beginPath(); context.moveTo(px, 0); context.lineTo(px, height); context.stroke(); }
    for (let i = -6; i <= 6; i++) { const py = height / 2 - i / 6 * height / 2; context.beginPath(); context.moveTo(0, py); context.lineTo(width, py); context.stroke(); }
    context.strokeStyle = '#132238'; context.lineWidth = 1.6; context.beginPath(); context.moveTo(0, height / 2); context.lineTo(width, height / 2); context.moveTo(width / 2, 0); context.lineTo(width / 2, height); context.stroke();
    context.strokeStyle = '#159a58'; context.lineWidth = 2.6; context.beginPath(); let drawing = false;
    for (let px = 0; px <= width; px += 2) { const x = (px - width / 2) / (width / 2) * 10; let y: number; try { y = evaluateExpression(expression, x); } catch { drawing = false; continue; } if (!Number.isFinite(y) || Math.abs(y) > 20) { drawing = false; continue; } const py = height / 2 - y / 12 * height / 2; if (!drawing) { context.moveTo(px, py); drawing = true; } else context.lineTo(px, py); }
    context.stroke();
  }, [mode, expression]);

  const calculate = (event?: FormEvent) => {
    event?.preventDefault();
    try { const value = evaluateExpression(scientific); setScientificResult(`= ${Number(value.toFixed(10))}`); }
    catch (error) { setScientificResult(error instanceof Error ? error.message : 'Xato'); }
  };

  const append = (value: string) => { setScientific((current) => current + value); };

  return <aside className="calculator-pane">
    <div className="calculator-pane__head"><strong>🧮 Kalkulyator</strong><button type="button" className="btn btn-red" onClick={onClose}>✕</button></div>
    <div className="tab-bar calculator-tabs"><button type="button" className={mode === 'graph' ? 'tab tab--active' : 'tab'} onClick={() => setMode('graph')}>Graphing</button><button type="button" className={mode === 'scientific' ? 'tab tab--active' : 'tab'} onClick={() => setMode('scientific')}>Scientific</button><button type="button" className={mode === 'offline' ? 'tab tab--active' : 'tab'} onClick={() => setMode('offline')}>Offline</button></div>
    {mode === 'graph' && <div className="desmos-canvas-host">{!desmosReady && <div className="calculator-loading"><div className="spinner" /><p>Desmos yuklanmoqda…</p><button className="btn btn-out" onClick={() => { setDesmosError(true); setMode('offline'); }}>Offline rejimga o‘tish</button></div>}<div ref={graphHost} className="desmos-mount" /></div>}
    {mode === 'scientific' && <div className="scientific-calculator"><form onSubmit={calculate}><input value={scientific} onChange={(event) => setScientific(event.target.value)} placeholder="Hisoblash: (12 + 8) * 3 / 5" autoFocus /><output>{scientificResult}</output></form><div className="calculator-keypad">{['sin(', 'cos(', 'tan(', 'sqrt(', 'ln(', 'log(', 'pi', '(', ')', '^', '7', '8', '9', '÷', '4', '5', '6', '×', '1', '2', '3', '−', '0', '.', 'x', '+'].map((key) => <button type="button" key={key} onClick={() => append(key)}>{key}</button>)}<button type="button" className="calculator-keypad__clear" onClick={() => { setScientific(''); setScientificResult('= 0'); }}>C</button><button type="button" className="calculator-keypad__equals" onClick={() => calculate()}>=</button></div></div>}
    {mode === 'offline' && <div className="offline-calculator"><label>Grafik funksiyasi<input value={expression} onChange={(event) => setExpression(event.target.value)} placeholder="x^2 - 4" /></label><canvas ref={canvas} width={520} height={280} /><form onSubmit={calculate}><input value={scientific} onChange={(event) => setScientific(event.target.value)} placeholder="(12 + 8) * 3 / 5" /><output>{scientificResult}</output></form><div className="calculator-keypad">{['sqrt(', 'sin(', 'cos(', 'pi', '^', '7', '8', '9', '÷', '4', '5', '6', '×', '1', '2', '3', '−', '0', '.', '(', ')', '+'].map((key) => <button type="button" key={key} onClick={() => append(key)}>{key}</button>)}<button type="button" className="calculator-keypad__clear" onClick={() => { setScientific(''); setScientificResult('= 0'); }}>C</button><button type="button" className="calculator-keypad__equals" onClick={() => calculate()}>=</button></div><p className="muted">Offline rejim internetni talab qilmaydi. Qo‘llab-quvvatlanadi: + − × ÷ ^, sin, cos, tan, sqrt, abs, ln, log, pi, e, x.</p></div>}
  </aside>;
}
