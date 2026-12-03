import { useTranslation } from 'react-i18next';

export function ErrorFallback() {
  const { t } = useTranslation();

  return (
    <div className="message-card" role="alert">
      <h1>{t('error.title')}</h1>
      <button type="button" className="button" onClick={() => window.location.reload()}>
        {t('error.reload')}
      </button>
    </div>
  );
}
