import { useTranslation } from 'react-i18next';

import type { RecipeCardData } from './types';

/** The text label carries the meaning, so colour is not the only clue. */
export function DietBadge({ diet }: { diet: RecipeCardData['diet'] }) {
  const { t } = useTranslation();

  return (
    <span
      className={`inline-block rounded-full px-3 py-1 text-xs font-bold shadow-soft ${
        diet.is_veg ? 'bg-sage text-leaf' : 'bg-peach text-tomato-dark'
      }`}
    >
      <span aria-hidden="true">●</span> {t(`recipe.kinds.${diet.kind}`)}
    </span>
  );
}
