'use client';

import { useState } from 'react';

const exercises = [
  { text: '2 + 3 = ?', options: ['4', '5', '6'], answer: 1, hint: 'Ikki va uch sonini bir joyga qo‘shing.', solution: '2 dan 3 ta qo‘shsak: 3, 4, 5. Javob: 5.' },
  { text: '7 − 2 = ?', options: ['4', '5', '9'], answer: 1, hint: '7 dan 2 ta olib tashlang.', solution: '7, 6, 5. Javob: 5.' },
  { text: '4 + 4 = ?', options: ['6', '7', '8'], answer: 2, hint: 'To‘rtta narsani yana to‘rtta qo‘shing.', solution: '4 + 4 = 8. Javob: 8.' },
  { text: '9 − 3 = ?', options: ['6', '7', '3'], answer: 0, hint: '9 dan 3 ta qadam orqaga yuring.', solution: '9, 8, 7, 6. Javob: 6.' },
  { text: '1 + 6 = ?', options: ['7', '8', '5'], answer: 0, hint: '6 dan bir keyingi sonni toping.', solution: '6 dan keyin 7 keladi. Javob: 7.' },
];

export function MasteryDemo() {
  const [index, setIndex] = useState(0);
  const [correct, setCorrect] = useState(0);
  const [selected, setSelected] = useState<number | null>(null);
  const [hint, setHint] = useState(0);
  const [finished, setFinished] = useState(false);
  const task = exercises[index];
  const passed = correct / exercises.length >= 0.8;

  function choose(option: number) {
    if (selected !== null) return;
    setSelected(option);
    if (option === task.answer) setCorrect((value) => value + 1);
  }

  function next() {
    if (index === exercises.length - 1) setFinished(true);
    else {
      setIndex((value) => value + 1);
      setSelected(null);
      setHint(0);
    }
  }

  return (
    <div className="demo" aria-live="polite">
      <div className="demo__top">
        <span><i className="dot dot--green" /> Interaktiv namuna</span>
        <span>{Math.min(index + 1, exercises.length)} / {exercises.length}</span>
      </div>
      <div className="progress-track"><span style={{ width: `${finished ? 100 : (index / exercises.length) * 100}%` }} /></div>
      {finished ? (
        <div className="demo__result">
          <span className="result-icon">{passed ? '✓' : '↻'}</span>
          <h3>{passed ? 'Mavzu mustahkamlandi' : 'Yana bir urinish kerak'}</h3>
          <p>{correct} / {exercises.length} to‘g‘ri. {passed ? 'Keyingi bosqich ochildi. Xuddi shunday tizim har bir mavzuda ishlaydi.' : '4/5 dan kam bo‘lsa, yangi o‘xshash mashqlar beriladi.'}</p>
          <button className="button button--dark" onClick={() => { setIndex(0); setCorrect(0); setSelected(null); setHint(0); setFinished(false); }}>Qayta sinash</button>
        </div>
      ) : (
        <>
          <div className="demo__subject">Matematika · Qo‘shish va ayirish</div>
          <h3 className="demo__question">{task.text}</h3>
          <div className="demo__options">
            {task.options.map((option, optionIndex) => (
              <button
                key={option}
                className={`option ${selected === optionIndex ? (optionIndex === task.answer ? 'option--correct' : 'option--wrong') : ''}`}
                onClick={() => choose(optionIndex)}
                disabled={selected !== null}
              >{option}</button>
            ))}
          </div>
          {selected !== null && (
            <div className={`feedback ${selected === task.answer ? 'feedback--good' : 'feedback--retry'}`}>
              <b>{selected === task.answer ? 'To‘g‘ri! Barakalla.' : 'Xato bo‘ldi — bu o‘rganishning bir qismi.'}</b>
              {selected !== task.answer && hint > 0 && <p>{task.solution}</p>}
            </div>
          )}
          <div className="demo__actions">
            {selected === null ? (
              <button className="hint-button" onClick={() => setHint((value) => Math.min(2, value + 1))} disabled={hint === 2}>
                {hint === 0 ? '💡 Hint kerakmi?' : hint === 1 ? task.hint : task.solution}
              </button>
            ) : <button className="button button--dark button--small" onClick={next}>{index === exercises.length - 1 ? 'Natijani ko‘rish' : 'Keyingi mashq →'}</button>}
            {selected !== null && <span className="demo__mastery">To‘g‘ri javoblar: <b>{correct}</b></span>}
          </div>
        </>
      )}
    </div>
  );
}
