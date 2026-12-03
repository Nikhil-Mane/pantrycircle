import { useTranslation } from 'react-i18next';

import { Alert } from '../../components/form/Alert';
import { useApiErrors } from '../../lib/useApiErrors';
import { RatingSummary } from './RatingSummary';
import { ShareButton } from './ShareButton';
import { StarInput } from './StarInput';
import { useEngagement } from './useEngagement';

interface Props {
  recipeId: string;
  title: string;
  isOwner: boolean;
}

/** Rating, saving and sharing for a recipe page. */
export function RecipeActions({ recipeId, title, isOwner }: Props) {
  const { t } = useTranslation();
  const { engagement, rate, save } = useEngagement(recipeId);
  const { formError } = useApiErrors(engagement.error ?? rate.error ?? save.error);
  const data = engagement.data;

  return (
    <section
      className="card flex flex-wrap items-center gap-4 sm:p-5"
      aria-label={t('social.actions')}
    >
      {formError && <Alert tone="error">{formError}</Alert>}
      {data && (
        <>
          <p className="font-bold">
            <RatingSummary average={data.rating_average} count={data.rating_count} />
          </p>
          {/* Creators cannot rate their own recipes. */}
          {!isOwner && (
            <StarInput value={data.my_rating} disabled={rate.isPending} onChange={rate.mutate} />
          )}
          <button
            type="button"
            className="chip-button"
            aria-pressed={data.is_saved}
            disabled={save.isPending}
            onClick={() => save.mutate(!data.is_saved)}
          >
            {data.is_saved ? t('social.saved') : t('social.save')}
          </button>
        </>
      )}
      <ShareButton title={title} path={`/recipes/${recipeId}`} />
    </section>
  );
}
