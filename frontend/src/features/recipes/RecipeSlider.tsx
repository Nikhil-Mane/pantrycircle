import { useQuery } from '@tanstack/react-query';
import { useId, useRef } from 'react';
import { useTranslation } from 'react-i18next';

import { searchRecipes } from './api';
import { RecipeCard } from './RecipeCard';

const SLIDER_LIMIT = '24';
const ARROW_CLASS =
  'hidden size-11 shrink-0 place-items-center rounded-full bg-forest text-2xl leading-none text-white shadow-soft transition hover:bg-forest-dark sm:grid';

interface Props {
  title: string;
  /** Search filters that choose which recipes appear. */
  filters: Record<string, string>;
  emptyText: string;
  /** Saved recipes use inverted colours, so the two rows are easy to tell apart. */
  inverted?: boolean;
}

/** Recipes in a row. The arrows sit outside the cards, so they never cover text. */
export function RecipeSlider({ title, filters, emptyText, inverted }: Props) {
  const { t } = useTranslation();
  const titleId = useId();
  const track = useRef<HTMLUListElement>(null);
  const recipes = useQuery({
    queryKey: ['recipes', 'slider', filters],
    queryFn: ({ signal }) =>
      searchRecipes(
        new URLSearchParams({ ...filters, sort: 'newest', limit: SLIDER_LIMIT }),
        signal,
      ),
  });

  const scroll = (direction: -1 | 1) =>
    track.current?.scrollBy({
      left: direction * track.current.clientWidth * 0.9,
      behavior: 'smooth',
    });

  return (
    <section className="page pb-10" aria-labelledby={titleId}>
      <h2 id={titleId}>{title}</h2>
      {recipes.isPending && <p role="status">{t('common.loading')}</p>}
      {recipes.isError && <p role="alert">{t('errors.unknown_error')}</p>}
      {recipes.data?.items.length === 0 && (
        <p className="mt-3 rounded-3xl bg-butter p-8 text-center">{emptyText}</p>
      )}
      {recipes.data && recipes.data.items.length > 0 && (
        <div className="mt-3 flex items-center gap-2">
          <button
            type="button"
            className={ARROW_CLASS}
            aria-label={`${title}: ${t('recipe.previous')}`}
            onClick={() => scroll(-1)}
          >
            ‹
          </button>
          {/* Phones swipe through the row; wider screens also have arrows. */}
          <ul
            className="flex min-w-0 flex-1 snap-x snap-mandatory gap-4 overflow-x-auto px-1 py-3"
            ref={track}
          >
            {recipes.data.items.map((recipe) => (
              <li key={recipe.id} className="shrink-0 grow-0 basis-[85%] snap-start sm:basis-72">
                <RecipeCard recipe={recipe} inverted={inverted} />
              </li>
            ))}
          </ul>
          <button
            type="button"
            className={ARROW_CLASS}
            aria-label={`${title}: ${t('recipe.next')}`}
            onClick={() => scroll(1)}
          >
            ›
          </button>
        </div>
      )}
    </section>
  );
}
