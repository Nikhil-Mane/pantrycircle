import i18n, { type BackendModule, type ResourceKey } from 'i18next';
import { initReactI18next } from 'react-i18next';

import { initialLanguage } from './languages';
import en from './locales/en.json';

// English is built in. Each other language is downloaded only when it is needed.
const loaders = import.meta.glob<ResourceKey>(['./locales/*.json', '!./locales/en.json'], {
  import: 'default',
});

const lazyLocales: BackendModule = {
  type: 'backend',
  init: () => {},
  read: (language, _namespace, callback) => {
    const load = loaders[`./locales/${language}.json`];
    if (!load) {
      callback(new Error(`No translation for ${language}`), null);
      return;
    }
    load().then(
      (messages) => callback(null, messages),
      (error: Error) => callback(error, null),
    );
  },
};

// Screen readers and browser translation rely on the page naming its language.
i18n.on('languageChanged', (language) => {
  document.documentElement.lang = language;
});

/** Resolves once the starting language is ready, so the page never flashes in English. */
export const i18nReady = i18n
  .use(lazyLocales)
  .use(initReactI18next)
  .init({
    resources: { en: { translation: en } },
    partialBundledLanguages: true,
    lng: initialLanguage(),
    fallbackLng: 'en',
    react: { useSuspense: false },
    // React already escapes rendered text.
    interpolation: { escapeValue: false },
  });

export default i18n;
