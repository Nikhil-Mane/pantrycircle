import { useMutation, useQuery, useQueryClient } from '@tanstack/react-query';
import { useTranslation } from 'react-i18next';
import { Link } from 'react-router';

import { Alert } from '../../components/form/Alert';
import { useApiErrors } from '../../lib/useApiErrors';
import { decide, fetchQueue, type ReviewItem } from './api';

function Preview({ item }: { item: ReviewItem }) {
  const { t } = useTranslation();
  if (!item.preview_url) return null;
  return item.preview_kind === 'video' ? (
    <video
      className="max-h-56 max-w-full rounded-2xl"
      src={item.preview_url}
      controls
      preload="metadata"
      aria-label={item.excerpt}
    />
  ) : (
    <img
      className="max-h-56 max-w-full rounded-2xl"
      src={item.preview_url}
      alt={t('admin.preview')}
    />
  );
}

export function ReviewQueue() {
  const { t, i18n } = useTranslation();
  const queryClient = useQueryClient();
  const queue = useQuery({
    queryKey: ['admin', 'queue'],
    queryFn: ({ signal }) => fetchQueue(signal),
  });
  const decision = useMutation({
    mutationFn: ({ id, choice }: { id: string; choice: 'approve' | 'block' }) => decide(id, choice),
    // Also refreshed after an error, since the item may have been decided elsewhere.
    onSettled: () => queryClient.invalidateQueries({ queryKey: ['admin'] }),
  });
  const { formError } = useApiErrors(queue.error ?? decision.error);
  const date = new Intl.DateTimeFormat(i18n.language, { dateStyle: 'medium', timeStyle: 'short' });

  return (
    <section className="card flex flex-col gap-4 wrap-anywhere" aria-labelledby="queue-title">
      <h2 id="queue-title">
        {t('admin.queue')} {queue.data && `(${queue.data.total})`}
      </h2>
      {formError && <Alert tone="error">{formError}</Alert>}
      {queue.isPending && <p role="status">{t('common.loading')}</p>}
      {queue.data?.items.length === 0 && <p>{t('admin.empty')}</p>}
      <ul className="divide-y divide-line">
        {queue.data?.items.map((item) => (
          <li key={item.id} className="flex flex-col items-start gap-1.5 py-4">
            <p className="flex flex-wrap gap-2">
              <strong>{t(`admin.types.${item.content_type}`)}</strong>
              <Link to={`/u/${item.author_username}`}>{item.author_username}</Link>
              <span>{date.format(new Date(item.created_at))}</span>
            </p>
            <p className="text-sm text-muted">
              {t('admin.why', { reason: item.reason, provider: item.provider })}
            </p>
            <p className="max-h-32 overflow-auto whitespace-pre-line">{item.excerpt}</p>
            <Preview item={item} />
            {item.recipe_id && (
              <Link to={`/recipes/${item.recipe_id}`}>{t('admin.openRecipe')}</Link>
            )}
            <div className="flex flex-wrap gap-2">
              {(['approve', 'block'] as const).map((choice) => (
                <button
                  key={choice}
                  type="button"
                  className="chip-button"
                  disabled={decision.isPending}
                  onClick={() => decision.mutate({ id: item.id, choice })}
                >
                  {t(`admin.${choice}`)}
                </button>
              ))}
            </div>
          </li>
        ))}
      </ul>
    </section>
  );
}
