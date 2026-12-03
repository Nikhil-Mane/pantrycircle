import { useMutation, useQuery, useQueryClient } from '@tanstack/react-query';
import { useTranslation } from 'react-i18next';
import { Link, useLocation, useNavigate, useParams } from 'react-router';

import { Alert } from '../../../components/form/Alert';
import { useApiErrors } from '../../../lib/useApiErrors';
import { fetchRecipe, updateRecipe } from '../api';
import type { RecipeInput } from '../types';
import { MediaManager } from './MediaManager';
import { RecipeForm } from './RecipeForm';

export function EditRecipePage() {
  const { t } = useTranslation();
  const { recipeId = '' } = useParams();
  const navigate = useNavigate();
  const queryClient = useQueryClient();
  const failedFiles = (useLocation().state as { failedFiles?: string[] } | null)?.failedFiles;
  const queryKey = ['recipe', recipeId];
  const query = useQuery({
    queryKey,
    queryFn: ({ signal }) => fetchRecipe(recipeId, signal),
    // A background refresh must not replace what the owner is typing.
    refetchOnWindowFocus: false,
  });
  const save = useMutation({
    mutationFn: (input: RecipeInput) => updateRecipe(recipeId, input, query.data?.version ?? 0),
    onSuccess: (updated) => {
      queryClient.setQueryData(queryKey, updated);
      void queryClient.invalidateQueries({ queryKey: ['recipes'] });
      navigate(`/recipes/${recipeId}`);
    },
  });
  const { formError } = useApiErrors(query.error);

  if (query.isPending) {
    return (
      <p className="message-card" role="status">
        {t('common.loading')}
      </p>
    );
  }
  if (query.isError || !query.data.is_owner) {
    return (
      <div className="message-card">
        <Alert tone="error">{formError ?? t('errors.forbidden')}</Alert>
      </div>
    );
  }

  return (
    <>
      <section className="form-card form-card--wide">
        <h1>{t('editor.editTitle')}</h1>
        <Link to={`/recipes/${recipeId}`}>{t('editor.backToRecipe')}</Link>
        {failedFiles && failedFiles.length > 0 && (
          <Alert tone="error">{t('editor.failed', { files: failedFiles.join(', ') })}</Alert>
        )}
        <h2>{t('editor.media')}</h2>
        <MediaManager
          recipe={query.data}
          onChanged={() => queryClient.invalidateQueries({ queryKey })}
        />
      </section>
      <section className="form-card form-card--wide">
        <RecipeForm
          recipe={query.data}
          isSaving={save.isPending}
          error={save.error}
          submitLabel={t('common.save')}
          onSubmit={(input) => save.mutate(input)}
        />
      </section>
    </>
  );
}
