import { useTranslation } from 'react-i18next';

import { useSystemStatus } from './useSystemStatus';

/** A banner that appears only when the service cannot be reached. */
export function SystemStatus() {
  const { t } = useTranslation();
  const { isError, isFetching, refetch } = useSystemStatus();

  if (!isError) {
    return null;
  }

  return (
    <div
      role="alert"
      className="flex flex-wrap items-center justify-center gap-4 bg-peach px-4 py-3 font-bold text-forest-dark"
    >
      <p>{t('status.unavailable')}</p>
      <button type="button" className="button" disabled={isFetching} onClick={() => refetch()}>
        {t('status.retry')}
      </button>
    </div>
  );
}
