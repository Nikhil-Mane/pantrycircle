import { useTranslation } from 'react-i18next';

import { Alert } from '../../components/form/Alert';
import { useCurrentUser } from '../auth/useCurrentUser';
import { AccountPanel } from './AccountPanel';
import { ReviewQueue } from './ReviewQueue';

export function AdminPage() {
  const { t } = useTranslation();
  const { data: user } = useCurrentUser();

  // Only guides the interface. The server refuses everyone else.
  if (!user?.is_admin) {
    return (
      <div className="message-card">
        <Alert tone="error">{t('errors.forbidden_admin')}</Alert>
      </div>
    );
  }

  return (
    <div className="page flex flex-col gap-5 py-4 sm:py-6">
      <h1>{t('admin.title')}</h1>
      <div className="grid items-start gap-5 lg:grid-cols-[1.5fr_1fr]">
        <ReviewQueue />
        <AccountPanel />
      </div>
    </div>
  );
}
