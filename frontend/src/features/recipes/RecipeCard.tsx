import { useTranslation } from 'react-i18next';
import { Link } from 'react-router';

import { RatingSummary } from '../social/RatingSummary';
import { DietBadge } from './DietBadge';
import type { RecipeCardData } from './types';
import { useFormatters } from './useFormatters';

interface Props {
  recipe: RecipeCardData;
  /** Dark colours, used for saved recipes. */
  inverted?: boolean;
}

export function RecipeCard({ recipe, inverted }: Props) {
  const { t } = useTranslation();
  const format = useFormatters();
  const muted = inverted ? 'text-mist' : 'text-muted';
  const facts = [
    `⏱ ${t('recipe.minutes', { count: recipe.total_minutes })}`,
    recipe.cost_amount === null ? null : format.money(recipe.cost_amount, recipe.cost_currency),
    recipe.calories === null ? null : t('recipe.kcal', { value: recipe.calories }),
    t('recipe.views', { count: recipe.view_count }),
  ].filter((fact): fact is string => fact !== null);

  return (
    <article
      className={`group relative flex h-full flex-col overflow-hidden rounded-3xl shadow-soft ring-1 ring-line transition duration-300 focus-within:-translate-y-1 focus-within:shadow-lift hover:-translate-y-1 hover:shadow-lift ${
        inverted ? 'bg-forest text-white' : 'bg-white'
      }`}
    >
      <div className="relative aspect-4/3 overflow-hidden bg-sage">
        {recipe.cover_url ? (
          <img
            src={recipe.cover_url}
            alt=""
            loading="lazy"
            className="size-full object-cover transition duration-500 group-hover:scale-105"
          />
        ) : (
          <span className="grid size-full place-items-center text-6xl" aria-hidden="true">
            🍲
          </span>
        )}
        <div className="absolute top-3 left-3 flex flex-wrap gap-1.5">
          <DietBadge diet={recipe.diet} />
          {recipe.status !== 'published' && (
            <span className="badge">{t(`moderation.recipeBadge.${recipe.status}`)}</span>
          )}
        </div>
      </div>
      <div className="flex flex-1 flex-col gap-2 p-4 wrap-anywhere sm:p-5">
        <div>
          <h3 className="text-xl">
            {/* The pseudo-element makes the whole card clickable with a single link. */}
            <Link
              to={`/recipes/${recipe.id}`}
              className={`no-underline after:absolute after:inset-0 ${
                inverted ? 'text-white' : 'text-ink'
              }`}
            >
              {recipe.title}
            </Link>
          </h3>
          <p className={`text-sm ${muted}`}>{t('recipe.by', { name: recipe.creator.username })}</p>
        </div>
        <p className="text-sm font-bold">
          <RatingSummary average={recipe.rating_average} count={recipe.rating_count} /> ·{' '}
          {t('social.commentCount', { count: recipe.comment_count })}
        </p>
        <p className="line-clamp-2 text-sm">{recipe.ingredient_preview.join(', ')}</p>
        <ul className="mt-auto flex flex-wrap gap-1.5 pt-1 text-xs font-semibold text-ink">
          {facts.map((fact) => (
            <li key={fact} className="rounded-full bg-butter px-2.5 py-1">
              {fact}
            </li>
          ))}
        </ul>
        <p
          className={`border-t pt-2 text-xs ${muted} ${inverted ? 'border-white/20' : 'border-line'}`}
        >
          {t('recipe.speed')} {format.stars(recipe.speed)} · {t('recipe.difficulty')}{' '}
          {format.stars(recipe.difficulty)}
        </p>
      </div>
    </article>
  );
}
