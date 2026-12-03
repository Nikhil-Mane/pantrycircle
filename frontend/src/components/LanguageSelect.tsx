import { useTranslation } from 'react-i18next';

import { LANGUAGES, rememberLanguage } from '../i18n/languages';

export function LanguageSelect({ className }: { className?: string }) {
  const { t, i18n } = useTranslation();

  return (
    // Browser translation must leave each language's own name alone.
    <select
      className={`h-11 rounded-full bg-white px-2 text-sm font-bold text-forest shadow-soft ring-1 ring-line sm:px-3 ${className ?? ''}`}
      aria-label={t('nav.language')}
      translate="no"
      value={i18n.resolvedLanguage}
      onChange={(event) => {
        rememberLanguage(event.target.value);
        void i18n.changeLanguage(event.target.value);
      }}
    >
      {LANGUAGES.map((language) => (
        <option key={language.code} value={language.code} lang={language.code}>
          {language.name}
        </option>
      ))}
    </select>
  );
}
