'use client';

import Link from 'next/link';
import { FormEvent, useCallback, useEffect, useRef, useState } from 'react';
import type { PublicTest } from '@/lib/platform';
import { CalculatorPanel } from './CalculatorPanel';

type Result = {
  correct: number; total: number; percentage: number; score: number | null; multiplier: number | null; passed: boolean;
  results: boolean[][]; correct_answers: number[][]; module_summary: { name: string; correct: number; total: number }[];
};

export function CustomTestClient({ test }: { test: PublicTest }) {
  const [started, setStarted] = useState(false);
  const [moduleIndex, setModuleIndex] = useState(0);
  const [questionIndex, setQuestionIndex] = useState(0);
  const [answers, setAnswers] = useState<number[][]>([]);
  const [secondsLeft, setSecondsLeft] = useState(0);
  const [result, setResult] = useState<Result | null>(null);
  const [loading, setLoading] = useState(false);
  const [message, setMessage] = useState('');
  const [showCalculator, setShowCalculator] = useState(false);
  const [fullscreen, setFullscreen] = useState(false);
  const submitRef = useRef<(auto?: boolean) => void>(() => {});

  const module = test.modules[moduleIndex];
  const question = module?.questions[questionIndex];
  const totalMinutes = test.total_minutes;

  const start = () => {
    setAnswers(test.modules.map((item) => item.questions.map(() => -1)));
    setModuleIndex(0);
    setQuestionIndex(0);
    setSecondsLeft(test.modules[0].minutes * 60);
    setResult(null);
    setMessage('');
    setStarted(true);
  };

  const finish = useCallback(async (auto = false) => {
    if (loading) return;
    if (!auto) {
      const unanswered = answers.flat().filter((answer) => answer < 0).length;
      if (unanswered && !window.confirm(`${unanswered} ta savol javobsiz. Test shunday holatda yakunlansinmi?`)) return;
    }
    setLoading(true);
    setMessage('');
    try {
      const response = await fetch(`/api/tests/${test.id}/submit`, {
        method: 'POST', headers: { 'Content-Type': 'application/json' },
        body: JSON.stringify({ answers: answers.map((moduleAnswers) => moduleAnswers.map((answer) => answer < 0 ? -1 : answer)) }),
      });
      const data = await response.json();
      if (!response.ok) throw new Error(data.detail || 'Testni tekshirib bo‘lmadi.');
      setResult(data);
      setStarted(false);
      if (document.fullscreenElement) await document.exitFullscreen().catch(() => {});
    } catch (error) {
      setMessage(error instanceof Error ? error.message : 'Xatolik yuz berdi.');
    } finally { setLoading(false); }
  }, [answers, loading, test.id]);

  useEffect(() => { submitRef.current = (auto = false) => { void finish(auto); }; }, [finish]);

  useEffect(() => {
    if (!started || result) return;
    const timer = window.setInterval(() => setSecondsLeft((value) => Math.max(0, value - 1)), 1000);
    return () => window.clearInterval(timer);
  }, [started, result]);

  useEffect(() => {
    if (!started || secondsLeft > 0 || result) return;
    if (moduleIndex < test.modules.length - 1) {
      const next = moduleIndex + 1;
      setModuleIndex(next);
      setQuestionIndex(0);
      setSecondsLeft(test.modules[next].minutes * 60);
      setMessage(`${moduleIndex + 1}-modul vaqti tugadi. ${next + 1}-modul boshlandi.`);
    } else {
      submitRef.current(true);
    }
  }, [secondsLeft, started, result, moduleIndex, test.modules]);

  const clock = `${String(Math.floor(secondsLeft / 60)).padStart(2, '0')}:${String(secondsLeft % 60).padStart(2, '0')}`;

  const choose = (value: number) => setAnswers((current) => current.map((moduleAnswers, mi) => mi === moduleIndex ? moduleAnswers.map((answer, qi) => qi === questionIndex ? value : answer) : moduleAnswers));

  const nextModule = () => {
    if (moduleIndex < test.modules.length - 1) {
      const next = moduleIndex + 1;
      setModuleIndex(next);
      setQuestionIndex(0);
      setSecondsLeft(test.modules[next].minutes * 60);
      setMessage('');
    } else void finish(false);
  };

  const enterFullscreen = async () => {
    try {
      await document.documentElement.requestFullscreen();
      setFullscreen(true);
      setShowCalculator(true);
    } catch { setFullscreen(false); setShowCalculator(true); }
  };

  if (result) {
    let flatIndex = 0;
    return <div className="exam-result-page">
      <div className={`exam-score-card ${result.passed ? 'exam-score-card--pass' : ''}`}><span className="eyebrow">TEST NATIJASI</span><div className="exam-score">{result.score ?? `${result.percentage}%`}{result.score !== null && <small> / {result.multiplier === 16 ? 1600 : 800}</small>}</div><h2>{result.passed ? 'Natija qoniqarli!' : 'Yana tayyorgarlik kerak'}</h2><p>{result.correct} / {result.total} to‘g‘ri · {result.percentage}%</p>{result.score !== null && <p className="muted">Bu Aqldor ichki taxminiy bali, rasmiy College Board bali emas.</p>}<div className="result-actions"><button className="button button--ghost" onClick={() => { setResult(null); setStarted(false); }}>Testlar ro‘yxati</button><Link className="button button--dark" href="/sat">SAT markaziga qaytish</Link></div></div>
      <div className="stats-grid" style={{ marginTop: 20 }}>{result.module_summary.map((item) => <article className="stat-card" key={item.name}><span>✓</span><div><b>{item.correct}/{item.total}</b><small>{item.name}</small></div></article>)}</div>
      <div className="answer-review" style={{ marginTop: 28 }}><h3>Javoblar tahlili</h3>{test.modules.map((mod, mi) => <div key={mod.name}><h4 style={{ marginTop: 20 }}>{mod.name}</h4>{mod.questions.map((item, qi) => { const index = flatIndex++; const correct = result.results[mi][qi]; return <article className={`review-item ${correct ? 'review-item--correct' : 'review-item--wrong'}`} key={`${mi}-${qi}`}><span className="review-mark">{correct ? '✓' : '×'}</span><div><b>{index + 1}. {item.q}</b><p>Sizning javob: {answers[mi][qi] >= 0 ? item.options[answers[mi][qi]] : 'Javobsiz'}</p>{!correct && <p>To‘g‘ri javob: <strong>{item.options[result.correct_answers[mi][qi]]}</strong></p>}</div></article>; })}</div>)}</div>
    </div>;
  }

  if (!started) return <div className="exam-intro"><div className="exam-full-card"><div><span className="eyebrow">TAYYORLIK</span><h2>{test.name}</h2><p>{test.modules.length} modul · {test.total_questions} savol · {totalMinutes} daqiqa. Vaqt tugagach modul avtomatik almashadi.</p></div><button className="button button--dark" onClick={start}>Testni boshlash →</button></div><div className="exam-module-grid" style={{ marginTop: 18 }}>{test.modules.map((mod, index) => <article className="exam-module-card" key={mod.name}><span className="exam-module-number">0{index + 1}</span><h2>{mod.name}</h2><p>{mod.minutes} daqiqa · {mod.questions.length} savol</p></article>)}</div><div className="exam-tools"><button className="btn btn-out" onClick={() => setShowCalculator(true)}>🧮 Kalkulyatorni sinash</button><span>Desmos yoki offline rejimidan foydalanishingiz mumkin.</span></div>{showCalculator && <CalculatorPanel onClose={() => setShowCalculator(false)} />}</div>;

  return <div className={fullscreen ? 'exam-runner exam-runner--fullscreen' : 'exam-runner'}>
    <div className="exam-runner__top"><div><span className="eyebrow">{test.name}</span><b>{moduleIndex + 1}-modul · {module.name} · {questionIndex + 1}/{module.questions.length}</b></div><div className="exam-runner__tools"><button type="button" className="btn btn-out" onClick={() => setShowCalculator((value) => !value)}>🧮 Kalkulyator</button>{!fullscreen && <button type="button" className="btn btn-out" onClick={enterFullscreen}>⛶ To‘liq ekran</button>}<div className={`exam-timer ${secondsLeft < 300 ? 'exam-timer--low' : ''}`}>⏱ {clock}</div></div></div>
    <div className="progress-track"><span style={{ width: `${(questionIndex / module.questions.length) * 100}%` }} /></div>
    <div className={`exam-split-body ${showCalculator ? 'calc-open' : ''}`}>
      {showCalculator && <CalculatorPanel onClose={() => setShowCalculator(false)} />}
      <div className="exam-test-pane"><h2 className="exam-question">{question.q}</h2><div className="player-options">{question.options.map((option, optionIndex) => <button type="button" key={option} className={`player-option ${answers[moduleIndex][questionIndex] === optionIndex ? 'player-option--selected' : ''}`} onClick={() => choose(optionIndex)}><span>{String.fromCharCode(65 + optionIndex)}</span>{option}</button>)}</div>
        {message && <div className="form-message form-message--error">{message}</div>}
        <div className="player-actions"><button type="button" className="button button--ghost button--small" disabled={questionIndex === 0} onClick={() => setQuestionIndex((value) => value - 1)}>← Oldingi</button><div>{questionIndex < module.questions.length - 1 ? <button type="button" className="button button--dark button--small" onClick={() => setQuestionIndex((value) => value + 1)}>Keyingi →</button> : <button type="button" className="button button--dark button--small" disabled={loading} onClick={nextModule}>{moduleIndex < test.modules.length - 1 ? 'Modulni tugatish →' : 'Testni tugatish'}</button>}</div></div>
        <div className="question-navigator">{module.questions.map((_, index) => <button type="button" key={index} className={`question-dot ${answers[moduleIndex][index] >= 0 ? 'question-dot--answered' : ''} ${index === questionIndex ? 'question-dot--current' : ''}`} onClick={() => setQuestionIndex(index)}>{index + 1}</button>)}</div>
      </div>
    </div>
  </div>;
}
