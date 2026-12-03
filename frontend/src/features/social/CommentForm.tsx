import { useMutation, useQueryClient } from '@tanstack/react-query';
import { useState, type FormEvent } from 'react';
import { useTranslation } from 'react-i18next';

import { Alert } from '../../components/form/Alert';
import { TextAreaField } from '../../components/form/Field';
import { useApiErrors } from '../../lib/useApiErrors';
import { postComment } from './api';

export function CommentForm({ recipeId }: { recipeId: string }) {
  const { t } = useTranslation();
  const queryClient = useQueryClient();
  const [text, setText] = useState('');
  // Kept until the post succeeds, so retrying cannot create a second copy.
  const [requestId, setRequestId] = useState(() => crypto.randomUUID());
  const post = useMutation({
    mutationFn: (body: string) => postComment(recipeId, body, requestId),
    onSuccess: () => {
      setText('');
      setRequestId(crypto.randomUUID());
      void queryClient.invalidateQueries({ queryKey: ['comments', recipeId] });
      void queryClient.invalidateQueries({ queryKey: ['engagement', recipeId] });
    },
  });
  const { formError } = useApiErrors(post.error);

  function handleSubmit(event: FormEvent) {
    event.preventDefault();
    if (text.trim()) post.mutate(text.trim());
  }

  return (
    <form className="form" onSubmit={handleSubmit}>
      {formError && <Alert tone="error">{formError}</Alert>}
      <TextAreaField
        hint={t('moderation.notice')}
        label={t('social.addComment')}
        value={text}
        maxLength={1000}
        rows={3}
        required
        onChange={(event) => setText(event.target.value)}
      />
      <button type="submit" className="button self-stretch sm:self-start" disabled={post.isPending}>
        {t('social.post')}
      </button>
    </form>
  );
}
