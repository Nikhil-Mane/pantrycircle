import { useMutation, useQueryClient } from '@tanstack/react-query';
import { useState } from 'react';
import { useTranslation } from 'react-i18next';
import { useNavigate } from 'react-router';

import { Alert } from '../../../components/form/Alert';
import { useApiErrors } from '../../../lib/useApiErrors';
import { deleteRecipe } from '../api';

/** Deletes the recipe with its photos, video, comments and ratings. A second click confirms. */
export function DeleteRecipeButton({ recipeId, username }: { recipeId: string; username: string }) {
  const { t } = useTranslation();
  const navigate = useNavigate();
  const queryClient = useQueryClient();
  const [armed, setArmed] = useState(false);
  const remove = useMutation({
    mutationFn: () => deleteRecipe(recipeId),
    onSuccess: () => {
      // Leave the page first, so it does not try to reload the recipe that is gone.
      navigate(`/u/${username}`);
      queryClient.removeQueries({ queryKey: ['recipe', recipeId] });
      void queryClient.invalidateQueries({ queryKey: ['recipes'] });
    },
  });
  const { formError } = useApiErrors(remove.error);

  return (
    <div className="flex flex-col items-start gap-2">
      {formError && <Alert tone="error">{formError}</Alert>}
      {armed && (
        <p className="field__error max-w-xl" role="status">
          {t('recipe.deleteConfirm')}
        </p>
      )}
      <div className="flex flex-wrap items-center gap-3">
        <button
          type="button"
          className="button button--outline border-tomato text-tomato-dark hover:bg-tomato hover:text-white"
          disabled={remove.isPending}
          onClick={() => (armed ? remove.mutate() : setArmed(true))}
        >
          {t('recipe.delete')}
        </button>
        {armed && !remove.isPending && (
          <button type="button" className="link-button" onClick={() => setArmed(false)}>
            {t('common.cancel')}
          </button>
        )}
      </div>
    </div>
  );
}
