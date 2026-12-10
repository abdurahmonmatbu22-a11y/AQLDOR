import rawContent from '@/data/public-content.json';

export type Subject = {
  slug: string;
  title: string;
  emoji: string;
  description: string;
  color: string;
};

export type Course = {
  slug: string;
  title: string;
  category: string;
  level: string;
  description: string;
  price: number;
  isFree: boolean;
  color: string;
  emoji: string;
  lessons: string[];
  featured: boolean;
};

export type QuizQuestion = {
  q: string;
  o: string[];
  hint: string;
};

export type Lesson = {
  slug: string;
  courseSlug: string;
  title: string;
  emoji: string;
  theory: string;
  formulas: string[];
  glossary: [string, string][];
  sample: string;
  sampleAnswer: string;
  quiz: QuizQuestion[];
};

export type PublicLesson = Lesson;
export type VocabularyWord = { en: string; uz: string };
export type ExamModule = { id: number; title: string; minutes: number; type: 'rw' | 'math' };
export type ExamQuestion = { m: number; p?: string; q: string; o: string[] };
export type PublicExamQuestion = ExamQuestion;
export type Book = { slug: string; title: string; price: number; desc: string; emoji: string; color: string };

export const content = rawContent as unknown as {
  subjects: Subject[];
  courses: Course[];
  lessons: Lesson[];
  vocabulary: VocabularyWord[];
  examModules: ExamModule[];
  examQuestions: ExamQuestion[];
  books: Book[];
};

export const subjects = content.subjects;
export const courses = content.courses;
export const lessons = content.lessons;
export const vocabulary = content.vocabulary;
export const examModules = content.examModules;
export const examQuestions = content.examQuestions;
export const books = content.books;

export function getCourse(slug: string) {
  return courses.find((course) => course.slug === slug);
}

export function getLesson(slug: string) {
  return lessons.find((lesson) => lesson.slug === slug);
}

export function getPublicLesson(slug: string): PublicLesson | null {
  return getLesson(slug) || null;
}

export function getPublicExamQuestions(moduleId = 0): PublicExamQuestion[] {
  return examQuestions.filter((question) => moduleId === 0 || question.m === moduleId);
}

export function formatPrice(value: number) {
  return new Intl.NumberFormat('uz-UZ').format(value) + ' so‘m';
}
