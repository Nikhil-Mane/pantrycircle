import { useMutation, useQuery, useQueryClient } from '@tanstack/react-query';
import { useTranslation } from 'react-i18next';

import { Alert } from '../../components/form/Alert';
import { useApiErrors } from '../../lib/useApiErrors';
import { fetchSocial, setSubscribed } from './api';

/** Follower counts, and the Subscribe button when looking at someone else. */
export function SubscriptionPanel({
  username,
  canSubscribe,
}: {
  username: string;
  canSubscribe: boolean;
}) {
  const { t } = useTranslation();
  const queryClient = useQueryClient();
  const queryKey = ['social', username];
  const social = useQuery({
    queryKey,
    queryFn: ({ signal }) => fetchSocial(username, signal),
  });
  const toggle = useMutation({
    mutationFn: (subscribed: boolean) => setSubscribed(username, subscribed),
    onSuccess: (summary) => {
      queryClient.setQueryData(queryKey, summary);
      // Recommendations and your own following count change as well.
      void queryClient.invalidateQueries({ queryKey: ['recipes'] });
      void queryClient.invalidateQueries({ queryKey: ['social'] });
    },
  });
  const { formError } = useApiErrors(social.error ?? toggle.error);
  const data = social.data;

  return (
    <div className="flex flex-wrap items-center gap-4">
      {formError && <Alert tone="error">{formError}</Alert>}
      {data && (
        <>
          <p className="flex gap-4 font-bold">
            <span>{t('subscription.followers', { count: data.followers })}</span>
            <span>{t('subscription.following', { count: data.following })}</span>
          </p>
          {canSubscribe && (
            <button
              type="button"
              className="chip-button"
              aria-pressed={data.is_following}
              disabled={toggle.isPending}
              onClick={() => toggle.mutate(!data.is_following)}
            >
              🔔 {data.is_following ? t('subscription.unsubscribe') : t('subscription.subscribe')}
            </button>
          )}
        </>
      )}
    </div>
  );
}
