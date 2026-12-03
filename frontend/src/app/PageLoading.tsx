import { useTranslation } from 'react-i18next';

export function PageLoading() {
  const { t } = useTranslation();

  return (
    <p className="message-card" role="status">
      {t('common.loading')}
    </p>
  );
}
