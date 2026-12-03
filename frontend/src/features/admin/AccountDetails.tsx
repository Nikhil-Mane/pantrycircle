import { useMutation, useQueryClient } from '@tanstack/react-query';
import { useTranslation } from 'react-i18next';

import { Alert } from '../../components/form/Alert';
import { useApiErrors } from '../../lib/useApiErrors';
import { liftSuspension, revokeWarning, type Account } from './api';
import { BanForm } from './BanForm';

export function AccountDetails({
  account,
  onBanned,
}: {
  account: Account;
  onBanned: (username: string) => void;
}) {
  const { t, i18n } = useTranslation();
  const queryClient = useQueryClient();
  const refresh = () => queryClient.invalidateQueries({ queryKey: ['admin'] });
  const revoke = useMutation({ mutationFn: revokeWarning, onSettled: refresh });
  const lift = useMutation({ mutationFn: liftSuspension, onSettled: refresh });
  const { formError } = useApiErrors(revoke.error ?? lift.error);
  const date = new Intl.DateTimeFormat(i18n.language, { dateStyle: 'medium', timeStyle: 'short' });

  return (
    <div className="flex flex-col items-start gap-3">
      {formError && <Alert tone="error">{formError}</Alert>}
      <p>
        <strong>{account.username}</strong> · {t(`admin.statuses.${account.status}`)}
        {account.suspended_until &&
          ` · ${t('admin.until', { date: date.format(new Date(account.suspended_until)) })}`}
      </p>
      <p>{t('admin.activeWarnings', { count: account.active_warnings })}</p>
      {account.status === 'suspended' && (
        <button
          type="button"
          className="chip-button"
          disabled={lift.isPending}
          onClick={() => lift.mutate(account.username)}
        >
          {t('admin.lift')}
        </button>
      )}
      <ul className="w-full divide-y divide-line">
        {account.warnings.map((warning) => (
          <li key={warning.id} className="flex flex-col items-start gap-1.5 py-3">
            <p className="text-sm text-muted">
              {t(`admin.types.${warning.content_type}`)} · {warning.reason} ·{' '}
              {date.format(new Date(warning.created_at))}
            </p>
            <p className="max-h-32 overflow-auto whitespace-pre-line">{warning.excerpt}</p>
            {warning.revoked ? (
              <span className="badge">{t('admin.reversed')}</span>
            ) : (
              <button
                type="button"
                className="link-button"
                disabled={revoke.isPending}
                onClick={() => revoke.mutate(warning.id)}
              >
                {t('admin.reverse')}
              </button>
            )}
          </li>
        ))}
      </ul>
      {!account.is_admin && (
        <BanForm username={account.username} onDone={() => onBanned(account.username)} />
      )}
    </div>
  );
}
