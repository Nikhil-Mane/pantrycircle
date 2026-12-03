import { useTranslation } from 'react-i18next';

import type { RecipeDetail } from '../types';
import { useFormatters } from '../useFormatters';

export function RecipeFacts({ recipe }: { recipe: RecipeDetail }) {
  const { t } = useTranslation();
  const format = useFormatters();
  const notStated = t('profile.genders.none');
  const facts: [string, string][] = [
    [t('recipe.time'), t('recipe.minutes', { count: recipe.total_minutes })],
    [t('recipe.speed'), format.stars(recipe.speed)],
    [t('recipe.difficulty'), format.stars(recipe.difficulty)],
    [
      t('recipe.cost'),
      recipe.cost_amount === null
        ? notStated
        : format.money(recipe.cost_amount, recipe.cost_currency),
    ],
    [
      t('recipe.calories'),
      recipe.calories === null ? notStated : t('recipe.kcal', { value: recipe.calories }),
    ],
    [
      t('recipe.protein'),
      recipe.protein_grams === null
        ? notStated
        : t('recipe.grams', { value: recipe.protein_grams }),
    ],
    [t('recipe.servings'), String(recipe.servings)],
    [t('recipe.cuisine'), t(`cuisines.${recipe.cuisine}`)],
    [t('recipe.course'), t(`courses.${recipe.course}`)],
    [t('recipe.viewsLabel'), String(recipe.view_count)],
    [t('recipe.uploadedOn'), format.date(recipe.created_at)],
  ];

  return (
    <>
      <dl className="grid grid-cols-[repeat(auto-fill,minmax(9rem,1fr))] gap-3">
        {facts.map(([label, value]) => (
          <div key={label} className="rounded-2xl bg-white px-4 py-3 shadow-soft ring-1 ring-line">
            <dt className="text-xs text-muted">{label}</dt>
            <dd className="font-bold">{value}</dd>
          </div>
        ))}
      </dl>
      <p className="-mt-2 text-sm text-muted">{t('recipe.perServing')}</p>
    </>
  );
}
