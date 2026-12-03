/** The languages the website offers. Each name is written in its own language. */
export const LANGUAGES = [
  { code: 'en', name: 'English' },
  { code: 'hi', name: 'हिन्दी' },
  { code: 'zh', name: '中文' },
  { code: 'ru', name: 'Русский' },
  { code: 'es', name: 'Español' },
  { code: 'fr', name: 'Français' },
] as const;

const STORAGE_KEY = 'pantrycircle.language';

const isSupported = (code: string) => LANGUAGES.some((language) => language.code === code);

/** The saved choice, or else the browser's preferred language, or else English. */
export function initialLanguage(): string {
  let saved: string | null = null;
  try {
    saved = window.localStorage.getItem(STORAGE_KEY);
  } catch {
    // Storage can be blocked; the browser's language is used instead.
  }
  const preferred = [saved, ...window.navigator.languages]
    .filter((code): code is string => Boolean(code))
    .map((code) => code.split('-')[0]?.toLowerCase() ?? '');
  return preferred.find(isSupported) ?? 'en';
}

export function rememberLanguage(code: string) {
  try {
    window.localStorage.setItem(STORAGE_KEY, code);
  } catch {
    // The choice then lasts only until the page is closed.
  }
}
