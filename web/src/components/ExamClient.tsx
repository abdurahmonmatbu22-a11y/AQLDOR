'use client';

import Link from 'next/link';
import { useCallback, useEffect, useRef, useState } from 'react';
import { ExamModule, PublicExamQuestion } from '@/lib/content';
import { CalculatorPanel } from './CalculatorPanel';

type Result = { correct: number; total: number; percentage: number; score: number; passed: boolean; results: boolean[]; correct_answers: number[] };

export function ExamClient({ modules, questions }: { modules: ExamModule[]; questions: PublicExamQuestion[] }) {
  const [moduleId, setModuleId] = useState(0);
  const [started, setStarted] = useState(false);
  const [moduleIndex, setModuleIndex] = useState(0);
  const [index, setIndex] = useState(0);
  const [answers, setAnswers] = useState<number[][]>([]);
  const [timeLeft, setTimeLeft] = useState(0);
  const [result, setResult] = useState<Result | null>(null);
  const [loading, setLoading] = useState(false);
  const [message, setMessage] = useState('');
  const [needsLogin, setNeedsLogin] = useState(false);
  const [showCalculator, setShowCalculator] = useState(false);
  const [fullscreen, setFullscreen] = useState(false);
  const submitRef = useRef<(auto?: boolean) => void>(() => {});

  const activeModules = moduleId === 0 ? modules : modules.filter((module) => module.id === moduleId);
  const module = activeModules[moduleIndex];
  const moduleQuestions = questions.filter((question) => question.m === module.id);
  const question = moduleQuestions[index];
  const activeQuestions = activeModules.flatMap((item) => questions.filter((question) => question.m === item.id));
  const totalMinutes = activeModules.reduce((sum, item) => sum + item.minutes, 0);

  const finish = useCallback(async (auto = false) => {
    if (loading) return;
    const flat = answers.flat().map((answer) => answer < 0 ? -1 : answer);
    if (!auto && flat.some((answer) => answer < 0) && !window.confirm('Javobsiz savollar bor. Imtihon shunday holatda yakunlansinmi?')) return;
    setLoading(true); setMessage('');
    try {
      const response = await fetch('/api/exam/submit', { method: 'POST', headers: { 'Content-Type': 'application/json' }, body: JSON.stringify({ module_id: moduleId, answers: flat }) });
      const data = await response.json();
      if (response.status === 401) { setNeedsLogin(true); setMessage('Imtihon natijasini saqlash uchun Telegram botdan kirish havolasini oling.'); return; }
      if (!response.ok) throw new Error(data.detail || 'Imtihonni tekshirib bo‘lmadi.');
      setResult(data); setStarted(false); setShowCalculator(false);
      if (document.fullscreenElement) await document.exitFullscreen().catch(() => {});
    } catch (error) { setMessage(error instanceof Error ? error.message : 'Xatolik yuz berdi.'); }
    finally { setLoading(false); }
  }, [answers, loading, moduleId]);

  useEffect(() => { submitRef.current = (auto = false) => { void finish(auto); }; }, [finish]);

  useEffect(() => {
    if (!started || result) return;
    const timer = window.setInterval(() => setTimeLeft((value) => Math.max(0, value - 1)), 1000);
    return () => window.clearInterval(timer);
  }, [started, result]);

  useEffect(() => {
    if (!started || timeLeft > 0 || result) return;
    if (moduleIndex < activeModules.length - 1) {
      const next = moduleIndex + 1; setModuleIndex(next); setIndex(0); setTimeLeft(activeModules[next].minutes * 60); setMessage(`${moduleIndex + 1}-modul vaqti tugadi. Keyingi modul boshlandi.`);
    } else submitRef.current(true);
  }, [timeLeft, started, result, moduleIndex, activeModules]);

  function start(id: number) {
    const selectedModules = id === 0 ? modules : modules.filter((module) => module.id === id);
    setModuleId(id); setAnswers(selectedModules.map((item) => questions.filter((question) => question.m === item.id).map(() => -1)));
    setModuleIndex(0); setIndex(0); setTimeLeft(selectedModules[0].minutes * 60); setResult(null); setMessage(''); setNeedsLogin(false); setStarted(true);
  }

  function choose(value: number) { setAnswers((current) => current.map((moduleAnswers, mi) => mi === moduleIndex ? moduleAnswers.map((answer, qi) => qi === index ? value : answer) : moduleAnswers)); }
  function nextModule() { if (moduleIndex < activeModules.length - 1) { const next = moduleIndex + 1; setModuleIndex(next); setIndex(0); setTimeLeft(activeModules[next].minutes * 60); setMessage(''); } else void finish(false); }
  async function enterFullscreen() { try { await document.documentElement.requestFullscreen(); setFullscreen(true); setShowCalculator(true); } catch { setFullscreen(false); setShowCalculator(true); } }
  const clock = `${String(Math.floor(timeLeft / 60)).padStart(2, '0')}:${String(timeLeft % 60).padStart(2, '0')}`;

  if (result) return <div className="exam-result-page"><div className={`exam-score-card ${result.passed ? 'exam-score-card--pass' : ''}`}><span className="eyebrow">IMTIHON NATIJASI</span><div className="exam-score">{result.score}<small> / 1600</small></div><h2>{result.passed ? 'O‘tish mezoniga yetdingiz!' : 'Yana tayyorgarlik kerak'}</h2><p>{result.correct} / {result.total} to‘g‘ri · {result.percentage}% · O‘tish mezoni 65%</p><p className="muted">Bu Aqldor ichki taxminiy bali, rasmiy College Board bali emas.</p><div className="result-actions"><button type="button" className="button button--ghost" onClick={() => { setResult(null); setStarted(false); }}>Modullarga qaytish</button><Link className="button button--dark" href="/kabinet">Kabinetda natijani ko‘rish</Link></div></div><div className="answer-review"><h3>Javoblar tahlili</h3>{activeQuestions.map((item, questionIndex) => <article key={`${item.m}-${questionIndex}`} className={`review-item ${result.results[questionIndex] ? 'review-item--correct' : 'review-item--wrong'}`}><span className="review-mark">{result.results[questionIndex] ? '✓' : '×'}</span><div><b>{questionIndex + 1}. {item.q}</b><p>Sizning javob: {answers.flat()[questionIndex] >= 0 ? item.o[answers.flat()[questionIndex]] : 'Javobsiz'}</p>{!result.results[questionIndex] && <p>To‘g‘ri javob: <strong>{item.o[result.correct_answers[questionIndex]]}</strong></p>}</div></article>)}</div></div>;

  if (!started) return <div className="exam-intro"><div className="exam-module-grid">{modules.map((item) => <article className="exam-module-card" key={item.id}><span className="exam-module-number">0{item.id}</span><h2>{item.title}</h2><p>{item.minutes} daqiqa · {questions.filter((question) => question.m === item.id).length} savol</p><button type="button" className="button button--ghost button--small" onClick={() => start(item.id)}>Modulni boshlash</button></article>)}</div><div className="exam-full-card"><div><span className="eyebrow">TO‘LIQ SINOV</span><h2>4 modul · 134 daqiqa · 1600 ball</h2><p>RW 32 + 32 daqiqa, Math 35 + 35 daqiqa. Har bir modul uchun alohida taymer, savol navigatsiyasi va kalkulyator.</p></div><button type="button" className="button button--dark" onClick={() => start(0)}>To‘liq imtihonni boshlash →</button></div><div className="exam-tools"><button type="button" className="btn btn-out" onClick={() => setShowCalculator(true)}>🧮 Kalkulyatorni sinash</button><a href="https://www.desmos.com/calculator" target="_blank" rel="noreferrer">Desmos sayti ↗</a><span>Desmos yoki offline graphing/scientific rejimi.</span></div>{showCalculator && <CalculatorPanel onClose={() => setShowCalculator(false)} />}</div>;

  return <div className={fullscreen ? 'exam-runner exam-runner--fullscreen' : 'exam-runner'}><div className="exam-runner__top"><div><span className="eyebrow">{moduleId === 0 ? 'TO‘LIQ IMTIHON' : module.title}</span><b>{moduleIndex + 1}-modul · {module.title} · {index + 1}/{moduleQuestions.length}</b></div><div className="exam-runner__tools"><button type="button" className="btn btn-out" onClick={() => setShowCalculator((value) => !value)}>🧮 Kalkulyator</button>{!fullscreen && <button type="button" className="btn btn-out" onClick={enterFullscreen}>⛶ To‘liq ekran</button>}<div className={`exam-timer ${timeLeft < 300 ? 'exam-timer--low' : ''}`}>⏱ {clock}</div></div></div><div className="progress-track"><span style={{ width: `${(index / moduleQuestions.length) * 100}%` }} /></div><div className={`exam-split-body ${showCalculator ? 'calc-open' : ''}`}>{showCalculator && <CalculatorPanel onClose={() => setShowCalculator(false)} />}<div className="exam-test-pane">{question.p && <p className="exam-passage">{question.p}</p>}<h2 className="exam-question">{question.q}</h2><div className="player-options">{question.o.map((option, optionIndex) => <button type="button" key={option} className={`player-option ${answers[moduleIndex][index] === optionIndex ? 'player-option--selected' : ''}`} onClick={() => choose(optionIndex)}><span>{String.fromCharCode(65 + optionIndex)}</span>{option}</button>)}</div>{message && <div className="form-message form-message--error">{message}{needsLogin && <a href="https://t.me/ziyona_bot" target="_blank" rel="noreferrer"> Aqldor bot ↗</a>}</div>}<div className="player-actions"><button type="button" className="button button--ghost button--small" disabled={index === 0} onClick={() => setIndex((value) => value - 1)}>← Oldingi</button><div>{index < moduleQuestions.length - 1 ? <button type="button" className="button button--dark button--small" onClick={() => setIndex((value) => value + 1)}>Keyingi →</button> : <button type="button" className="button button--dark button--small" disabled={loading} onClick={nextModule}>{moduleIndex < activeModules.length - 1 ? 'Modulni tugatish →' : 'Imtihonni tugatish'}</button>}</div></div><div className="question-navigator">{moduleQuestions.map((_, questionIndex) => <button type="button" key={questionIndex} className={`question-dot ${answers[moduleIndex][questionIndex] >= 0 ? 'question-dot--answered' : ''} ${questionIndex === index ? 'question-dot--current' : ''}`} onClick={() => setIndex(questionIndex)}>{questionIndex + 1}</button>)}</div></div></div></div>;
}
