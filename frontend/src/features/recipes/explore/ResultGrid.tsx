import { useTranslation } from 'react-i18next';

import { RecipeCard } from '../RecipeCard';
import type { RecipeCardData } from '../types';

export function ResultGrid({ recipes }: { recipes: RecipeCardData[] }) {
  const { t } = useTranslation();

  if (recipes.length === 0) {
    return (
      <p className="rounded-3xl bg-butter px-4 py-16 text-center" role="status">
        {t('explore.noResults')}
      </p>
    );
  }
  return (
    <ul className="grid grid-cols-[repeat(auto-fill,minmax(min(100%,17rem),1fr))] gap-5">
      {recipes.map((recipe) => (
        <li key={recipe.id}>
          <RecipeCard recipe={recipe} />
        </li>
      ))}
    </ul>
  );
}
