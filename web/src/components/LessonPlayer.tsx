'use client';

import Link from 'next/link';
import { FormEvent, useState } from 'react';
import { PublicLesson } from '@/lib/content';

type Result = {
  correct: number;
  total: number;
  passed: boolean;
  mastery: number;
  results: boolean[];
  correct_answers: number[];
  solutions: string[];
};

type Props = { lesson: PublicLesson; nextSlug?: string; nextTitle?: string };

export function LessonPlayer({ lesson, nextSlug, nextTitle }: Props) {
  const [index, setIndex] = useState(0);
  const [answers, setAnswers] = useState<number[]>(Array(lesson.quiz.length).fill(-1));
  const [hint, setHint] = useState(false);
  const [result, setResult] = useState<Result | null>(null);
  const [loading, setLoading] = useState(false);
  const [message, setMessage] = useState('');
  const [needsLogin, setNeedsLogin] = useState(false);
  const question = lesson.quiz[index];
  const answered = answers.filter((answer) => answer >= 0).length;

  function choose(value: number) {
    setAnswers((current) => current.map((answer, answerIndex) => answerIndex === index ? value : answer));
  }

  function retry() {
    setIndex(0);
    setAnswers(Array(lesson.quiz.length).fill(-1));
    setHint(false);
    setResult(null);
    setMessage('');
    setNeedsLogin(false);
  }

  async function submit(event: FormEvent) {
    event.preventDefault();
    if (answered !== lesson.quiz.length) {
      setMessage('Avval barcha savollarga javob bering.');
      return;
    }
    setLoading(true);
    setMessage('');
    try {
      const response = await fetch(`/api/lessons/${lesson.slug}/attempt`, {
        method: 'POST',
        headers: { 'Content-Type': 'application/json' },
        body: JSON.stringify({ answers }),
      });
      const data = await response.json();
      if (response.status === 401) {
        setNeedsLogin(true);
        setMessage('Natijani saqlash uchun Telegram botdan kirish havolasini oling.');
        return;
      }
      if (!response.ok) throw new Error(data.detail || 'Testni tekshirib bo‘lmadi.');
      setResult(data);
    } catch (err) {
      setMessage(err instanceof Error ? err.message : 'Xatolik yuz berdi.');
    } finally {
      setLoading(false);
    }
  }

  if (result) {
    return (
      <div className="lesson-result" aria-live="polite">
        <div className={`result-hero ${result.passed ? 'result-hero--pass' : 'result-hero--retry'}`}>
          <div className="mastery-ring" style={{ '--mastery': `${result.mastery * 3.6}deg` } as React.CSSProperties}>
            <span>{result.mastery}%</span>
          </div>
          <div>
            <span className="eyebrow">NATIJA</span>
            <h2>{result.passed ? 'Mavzu mustahkamlandi!' : 'Yana bir qadam qoldi'}</h2>
            <p>{result.correct} / {result.total} to‘g‘ri javob. {result.passed ? 'Keyingi bosqich siz uchun ochildi.' : '4/5 mezoniga yetish uchun mavzuni takrorlab ko‘ring.'}</p>
          </div>
        </div>
        <div className="result-actions">
          <button type="button" className="button button--ghost" onClick={retry}>Qayta sinash</button>
          {result.passed && nextSlug && <Link className="button button--dark" href={`/dars/${nextSlug}`}>Keyingi dars: {nextTitle} →</Link>}
          {result.passed && !nextSlug && <Link className="button button--dark" href="/kabinet">Kabinetga o‘tish →</Link>}
        </div>
        <div className="answer-review">
          <h3>Javoblarni ko‘rib chiqing</h3>
          {lesson.quiz.map((item, questionIndex) => (
            <article key={item.q} className={`review-item ${result.results[questionIndex] ? 'review-item--correct' : 'review-item--wrong'}`}>
              <span className="review-mark">{result.results[questionIndex] ? '✓' : '×'}</span>
              <div>
                <b>{questionIndex + 1}. {item.q}</b>
                <p>Sizning javobingiz: <strong>{item.o[answers[questionIndex]]}</strong></p>
                {!result.results[questionIndex] && <p>To‘g‘ri javob: <strong>{item.o[result.correct_answers[questionIndex]]}</strong></p>}
                <small>{result.solutions[questionIndex]}</small>
              </div>
            </article>
          ))}
        </div>
      </div>
    );
  }

  return (
    <form className="lesson-player" onSubmit={submit}>
      <div className="player-top">
        <span><i className="dot dot--green" /> Interaktiv mashq</span>
        <span>{index + 1} / {lesson.quiz.length}</span>
      </div>
      <div className="progress-track"><span style={{ width: `${(index / lesson.quiz.length) * 100}%` }} /></div>
      <div className="player-question">
        <span className="course-category">Savol {index + 1}</span>
        <h2>{question.q}</h2>
      </div>
      <div className="player-options">
        {question.o.map((option, optionIndex) => (
          <button
            type="button"
            key={option}
            className={`player-option ${answers[index] === optionIndex ? 'player-option--selected' : ''}`}
            onClick={() => choose(optionIndex)}
          >
            <span>{String.fromCharCode(65 + optionIndex)}</span>{option}
          </button>
        ))}
      </div>
      {hint && <div className="hint-box"><b>💡 Hint</b><p>{question.hint}</p></div>}
      {message && <div className="form-message form-message--error">{message}{needsLogin && <a href="https://t.me/ziyona_bot" target="_blank" rel="noreferrer"> Aqldor bot ↗</a>}</div>}
      <div className="player-actions">
        <button type="button" className="hint-button" onClick={() => setHint(true)} disabled={hint}>💡 Hint kerakmi?</button>
        <div>
          <button type="button" className="button button--ghost button--small" disabled={index === 0} onClick={() => { setIndex((value) => value - 1); setHint(false); }}>← Orqaga</button>
          {index < lesson.quiz.length - 1 ? (
            <button type="button" className="button button--dark button--small" onClick={() => { setIndex((value) => value + 1); setHint(false); }}>Keyingi →</button>
          ) : (
            <button className="button button--dark button--small" type="submit" disabled={loading}>{loading ? 'Tekshirilmoqda…' : 'Natijani ko‘rish'}</button>
          )}
        </div>
      </div>
      <div className="player-status">Javob berildi: <b>{answered} / {lesson.quiz.length}</b></div>
    </form>
  );
}
