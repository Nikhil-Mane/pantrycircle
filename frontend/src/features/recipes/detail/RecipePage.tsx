import { useQuery } from '@tanstack/react-query';
import { useTranslation } from 'react-i18next';
import { Link, useParams } from 'react-router';

import { Alert } from '../../../components/form/Alert';
import { Unavailable } from '../../../components/Unavailable';
import { isNotFound } from '../../../lib/apiClient';
import { useApiErrors } from '../../../lib/useApiErrors';
import { RemoveContentButton } from '../../admin/RemoveContentButton';
import { CommentSection } from '../../social/CommentSection';
import { RecipeActions } from '../../social/RecipeActions';
import { SubscriptionPanel } from '../../subscriptions/SubscriptionPanel';
import { fetchRecipe } from '../api';
import { DietBadge } from '../DietBadge';
import { DeleteRecipeButton } from './DeleteRecipeButton';
import { RecipeFacts } from './RecipeFacts';
import { RecipeGallery } from './RecipeGallery';

export function RecipePage() {
  const { t } = useTranslation();
  const { recipeId = '' } = useParams();
  const query = useQuery({
    queryKey: ['recipe', recipeId],
    queryFn: ({ signal }) => fetchRecipe(recipeId, signal),
  });
  const { formError } = useApiErrors(query.error);

  if (query.isPending) {
    return (
      <p className="message-card" role="status">
        {t('common.loading')}
      </p>
    );
  }
  if (isNotFound(query.error)) {
    return (
      <div className="message-card">
        <Unavailable title={t('unavailable.recipeTitle')} text={t('unavailable.recipeText')}>
          <Link to="/" className="button">
            {t('notFound.backHome')}
          </Link>
        </Unavailable>
      </div>
    );
  }
  if (query.isError) {
    return (
      <div className="message-card">
        <Alert tone="error">{formError}</Alert>
      </div>
    );
  }
  const recipe = query.data;

  return (
    <article className="page flex flex-col gap-5 py-4 wrap-anywhere sm:py-6">
      <header className="card flex flex-col items-start gap-3">
        {recipe.status !== 'published' && (
          <Alert tone="error">{t(`moderation.recipeNotice.${recipe.status}`)}</Alert>
        )}
        <DietBadge diet={recipe.diet} />
        <h1 className="sm:text-5xl">{recipe.title}</h1>
        <p className="flex items-center gap-2 font-bold">
          {recipe.creator.avatar_url && (
            <img
              src={recipe.creator.avatar_url}
              alt=""
              width="40"
              height="40"
              className="size-10 rounded-full object-cover"
            />
          )}
          <Link to={`/u/${recipe.creator.username}`}>{recipe.creator.username}</Link>
        </p>
        <SubscriptionPanel username={recipe.creator.username} canSubscribe={!recipe.is_owner} />
        {recipe.description && <p>{recipe.description}</p>}
        {recipe.tags.length > 0 && (
          <ul className="flex flex-wrap gap-1.5">
            {recipe.tags.map((tag) => (
              <li key={tag} className="badge">
                {tag}
              </li>
            ))}
          </ul>
        )}
        {recipe.is_owner && (
          <div className="flex flex-col items-start gap-3">
            <Link to={`/recipes/${recipe.id}/edit`} className="button">
              {t('recipe.edit')}
            </Link>
            <DeleteRecipeButton recipeId={recipe.id} username={recipe.creator.username} />
          </div>
        )}
        {recipe.status === 'published' && <RemoveContentButton type="recipe" id={recipe.id} />}
      </header>

      <RecipeGallery recipe={recipe} />
      <RecipeActions recipeId={recipe.id} title={recipe.title} isOwner={recipe.is_owner} />
      <RecipeFacts recipe={recipe} />

      <div className="grid items-start gap-5 lg:grid-cols-[1fr_1.6fr]">
        <section className="card flex flex-col gap-3">
          <h2>{t('recipe.ingredients')}</h2>
          <ul className="divide-y divide-line">
            {recipe.ingredients.map((item) => (
              <li key={item.name} className="py-2">
                <strong>{[item.quantity, item.unit].filter(Boolean).join(' ')}</strong> {item.name}
              </li>
            ))}
          </ul>
          <h2>{t('recipe.equipment')}</h2>
          {recipe.equipment.length ? (
            <ul className="list-inside list-disc marker:text-tomato">
              {recipe.equipment.map((name) => (
                <li key={name}>{name}</li>
              ))}
            </ul>
          ) : (
            <p>{t('recipe.noEquipment')}</p>
          )}
          <p className="text-sm text-muted">{t('recipe.dietCaution')}</p>
        </section>
        <section className="card flex flex-col gap-3">
          <h2>{t('recipe.method')}</h2>
          <ol className="flex flex-col gap-4">
            {recipe.steps.map((step, index) => (
              <li key={index} className="flex gap-3">
                <span
                  className="grid size-9 shrink-0 place-items-center rounded-full bg-forest font-bold text-white"
                  aria-hidden="true"
                >
                  {index + 1}
                </span>
                <p className="pt-1">{step}</p>
              </li>
            ))}
          </ol>
        </section>
      </div>
      <CommentSection key={recipe.id} recipeId={recipe.id} />
    </article>
  );
}
