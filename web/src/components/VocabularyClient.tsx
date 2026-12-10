'use client';

import { useEffect, useMemo, useState } from 'react';
import { vocabulary } from '@/lib/content';

type Tab = 'cards' | 'list' | 'test';
type TestQuestion = { word: string; options: string[]; correct: number };

function buildTest(): TestQuestion[] {
  const pool = [...vocabulary].sort(() => Math.random() - 0.5).slice(0, 5);
  return pool.map((item) => {
    const wrong = vocabulary.filter((entry) => entry.en !== item.en).sort(() => Math.random() - 0.5).slice(0, 3).map((entry) => entry.uz);
    const options = [...wrong, item.uz].sort(() => Math.random() - 0.5);
    return { word: item.en, options, correct: options.indexOf(item.uz) };
  });
}

export function VocabularyClient() {
  const [tab, setTab] = useState<Tab>('cards');
  const [index, setIndex] = useState(0);
  const [flipped, setFlipped] = useState(false);
  const [hard, setHard] = useState<string[]>([]);
  const [search, setSearch] = useState('');
  const [test, setTest] = useState<TestQuestion[]>([]);
  const [testIndex, setTestIndex] = useState(0);
  const [selected, setSelected] = useState<number | null>(null);
  const [score, setScore] = useState(0);
  const [finished, setFinished] = useState(false);
  const word = vocabulary[index];

  useEffect(() => {
    try { setHard(JSON.parse(localStorage.getItem('ziyona_hard_words') || '[]')); } catch { setHard([]); }
  }, []);

  const filtered = useMemo(() => vocabulary.filter((item) => `${item.en} ${item.uz}`.toLowerCase().includes(search.toLowerCase())), [search]);

  function speak(text: string) {
    if ('speechSynthesis' in window) {
      window.speechSynthesis.cancel();
      const utterance = new SpeechSynthesisUtterance(text);
      utterance.lang = 'en-US';
      utterance.rate = 0.85;
      window.speechSynthesis.speak(utterance);
    }
  }

  function toggleHard(value: string) {
    setHard((current) => {
      const next = current.includes(value) ? current.filter((item) => item !== value) : [...current, value];
      localStorage.setItem('ziyona_hard_words', JSON.stringify(next));
      return next;
    });
  }

  function nextCard(direction = 1) {
    setIndex((current) => (current + direction + vocabulary.length) % vocabulary.length);
    setFlipped(false);
  }

  function startTest() {
    setTest(buildTest());
    setTestIndex(0);
    setSelected(null);
    setScore(0);
    setFinished(false);
  }

  function choose(value: number) {
    if (selected !== null) return;
    setSelected(value);
    if (value === test[testIndex].correct) setScore((current) => current + 1);
  }

  function nextQuestion() {
    if (testIndex === test.length - 1) setFinished(true);
    else { setTestIndex((current) => current + 1); setSelected(null); }
  }

  return (
    <div className="vocabulary-app">
      <div className="tab-bar" role="tablist">
        <button type="button" className={tab === 'cards' ? 'tab tab--active' : 'tab'} onClick={() => setTab('cards')}>🃏 Kartochkalar</button>
        <button type="button" className={tab === 'list' ? 'tab tab--active' : 'tab'} onClick={() => setTab('list')}>📋 Barcha so‘zlar</button>
        <button type="button" className={tab === 'test' ? 'tab tab--active' : 'tab'} onClick={() => { setTab('test'); if (!test.length) startTest(); }}>✅ Vocabulary Test</button>
      </div>

      {tab === 'cards' && (
        <section className="vocab-section">
          <div className="vocab-toolbar"><span>{index + 1} / {vocabulary.length}</span><span>Qiyin so‘zlar: <b>{hard.length}</b></span></div>
          <button type="button" className={`flashcard ${flipped ? 'flashcard--flipped' : ''}`} onClick={() => setFlipped((value) => !value)}>
            <span className="flashcard-label">{flipped ? 'MA’NO' : 'INGLIZCHA'}</span>
            <strong>{flipped ? word.uz : word.en}</strong>
            <small>{flipped ? 'Tarjimani yopish uchun bosing' : 'Ma’noni ko‘rish uchun bosing'}</small>
          </button>
          <div className="vocab-actions">
            <button type="button" className="button button--ghost button--small" onClick={() => speak(word.en)}>🔊 Talaffuz</button>
            <button type="button" className="button button--ghost button--small" onClick={() => toggleHard(word.en)}>{hard.includes(word.en) ? '★ Qiyin' : '☆ Qiyin qilish'}</button>
            <button type="button" className="button button--ghost button--small" onClick={() => nextCard(-1)}>← Oldingi</button>
            <button type="button" className="button button--dark button--small" onClick={() => nextCard(1)}>Keyingi →</button>
          </div>
        </section>
      )}

      {tab === 'list' && (
        <section className="vocab-section">
          <input className="search-input" value={search} onChange={(event) => setSearch(event.target.value)} placeholder="So‘z yoki ma’no qidirish…" />
          <div className="word-table">
            <div className="word-row word-row--head"><span>So‘z</span><span>Ma’no</span><span>Amal</span></div>
            {filtered.map((item) => (
              <div className="word-row" key={item.en}>
                <b>{item.en}</b><span>{item.uz}</span>
                <div><button type="button" onClick={() => speak(item.en)} aria-label={`${item.en} talaffuzi`}>🔊</button><button type="button" onClick={() => toggleHard(item.en)} aria-label={`${item.en} qiyin belgisi`}>{hard.includes(item.en) ? '★' : '☆'}</button></div>
              </div>
            ))}
          </div>
        </section>
      )}

      {tab === 'test' && (
        <section className="vocab-section">
          {!test.length || finished ? (
            <div className="exam-result">
              <span className="result-icon">{score >= 4 ? '✓' : '↻'}</span>
              <h2>{score} / 5 to‘g‘ri</h2>
              <p>{score >= 4 ? 'Ajoyib! So‘z boyligingiz mustahkam.' : 'Kartochkalarni takrorlab, qayta sinab ko‘ring.'}</p>
              <button type="button" className="button button--dark" onClick={startTest}>Yangi test</button>
            </div>
          ) : (
            <div className="quiz-test">
              <div className="player-top"><span>Vocabulary Test</span><span>{testIndex + 1} / {test.length}</span></div>
              <div className="progress-track"><span style={{ width: `${(testIndex / test.length) * 100}%` }} /></div>
              <h2>“{test[testIndex].word}” so‘zining ma’nosi?</h2>
              <div className="player-options">
                {test[testIndex].options.map((option, optionIndex) => (
                  <button type="button" key={option} className={`player-option ${selected === optionIndex ? (optionIndex === test[testIndex].correct ? 'player-option--correct' : 'player-option--wrong') : ''}`} onClick={() => choose(optionIndex)} disabled={selected !== null}>
                    <span>{String.fromCharCode(65 + optionIndex)}</span>{option}
                  </button>
                ))}
              </div>
              {selected !== null && <div className={`feedback ${selected === test[testIndex].correct ? 'feedback--good' : 'feedback--retry'}`}><b>{selected === test[testIndex].correct ? 'To‘g‘ri!' : 'Xato. To‘g‘ri javob belgilandi.'}</b></div>}
              <div className="player-actions"><span className="player-status">To‘g‘ri: <b>{score}</b></span>{selected !== null && <button type="button" className="button button--dark button--small" onClick={nextQuestion}>{testIndex === test.length - 1 ? 'Natija' : 'Keyingi →'}</button>}</div>
            </div>
          )}
        </section>
      )}
    </div>
  );
}
