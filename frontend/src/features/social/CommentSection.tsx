import { useInfiniteQuery } from '@tanstack/react-query';
import { useTranslation } from 'react-i18next';

import { Alert } from '../../components/form/Alert';
import { useApiErrors } from '../../lib/useApiErrors';
import { fetchComments } from './api';
import { CommentForm } from './CommentForm';
import { CommentList } from './CommentList';

export function CommentSection({ recipeId }: { recipeId: string }) {
  const { t } = useTranslation();
  const comments = useInfiniteQuery({
    queryKey: ['comments', recipeId],
    queryFn: ({ pageParam, signal }) => fetchComments(recipeId, pageParam, signal),
    initialPageParam: '',
    getNextPageParam: (page) => page.next_cursor ?? undefined,
  });
  const { formError } = useApiErrors(comments.error);
  const items = comments.data?.pages.flatMap((page) => page.items) ?? [];

  return (
    <section className="card flex flex-col gap-4" aria-labelledby="comments-title">
      <h2 id="comments-title">{t('social.comments')}</h2>
      <CommentForm recipeId={recipeId} />
      {formError && <Alert tone="error">{formError}</Alert>}
      {comments.isPending && <p role="status">{t('common.loading')}</p>}
      {comments.isSuccess && <CommentList comments={items} />}
      {comments.hasNextPage && (
        <button
          type="button"
          className="chip-button"
          disabled={comments.isFetchingNextPage}
          onClick={() => comments.fetchNextPage()}
        >
          {t('social.olderComments')}
        </button>
      )}
    </section>
  );
}
