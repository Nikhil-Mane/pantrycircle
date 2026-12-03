import { useTranslation } from 'react-i18next';
import { Navigate, Outlet, useLocation } from 'react-router';

import { useCurrentUser } from './useCurrentUser';

/** Only guides the user interface. The server checks every request itself. */
export function RequireAuth() {
  const { t } = useTranslation();
  const location = useLocation();
  const { data: user, isPending, isError } = useCurrentUser();

  if (isPending) {
    return (
      <p className="message-card" role="status">
        {t('common.loading')}
      </p>
    );
  }
  if (isError) {
    return (
      <p className="message-card" role="alert">
        {t('errors.service_unavailable')}
      </p>
    );
  }
  if (!user) {
    return <Navigate to="/login" replace state={{ from: location.pathname }} />;
  }
  return <Outlet />;
}
