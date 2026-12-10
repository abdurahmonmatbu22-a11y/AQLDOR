export type PublicTest = {
  id: string;
  name: string;
  section: string;
  subject_slug?: string;
  status: string;
  hidden: boolean;
  total_questions: number;
  total_minutes: number;
  modules: { name: string; minutes: number; questions: { q: string; options: string[] }[] }[];
};

export type PublicBook = { slug: string; title: string; price: number; desc: string; emoji: string; color: string };
export type PublicSubject = { slug: string; title: string; emoji: string; description: string; color: string; accent?: string; soft?: string; custom?: boolean };
export type Company = {
  title: string; founder: string; director: string; manager: string; admin_name: string; admin_title: string;
  about: string; team: string; partners: string; phone: string; email: string; bot: string; terms: string;
};
export type Ad = { enabled: boolean; tag: string; title: string; text: string; button_text: string; button_url: string; image_key: string | null; video_key: string | null };
export type PlatformData = {
  design: import('@/components/DesignProvider').Design;
  ad: Ad;
  company: Company;
  subjects: PublicSubject[];
  courses: import('@/lib/content').Course[];
  books: PublicBook[];
  tests: PublicTest[];
};

const apiBase = process.env.API_INTERNAL_URL || 'http://127.0.0.1:8012';

export async function getPlatform(): Promise<PlatformData | null> {
  try {
    const response = await fetch(`${apiBase}/api/platform`, { cache: 'no-store' });
    return response.ok ? await response.json() : null;
  } catch { return null; }
}

export function mediaUrl(key: string | null | undefined) {
  return key ? `/api/media/${key}` : '';
}
