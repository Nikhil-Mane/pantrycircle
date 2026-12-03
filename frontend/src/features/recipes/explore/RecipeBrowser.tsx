import { useInfiniteQuery } from '@tanstack/react-query';
import { useState } from 'react';
import { useTranslation } from 'react-i18next';

import { Alert } from '../../../components/form/Alert';
import { useApiErrors } from '../../../lib/useApiErrors';
import { useDebouncedValue } from '../../../lib/useDebouncedValue';
import { searchRecipes } from '../api';
import { SORTS } from '../types';
import { FilterSelect } from './FilterControls';
import { FilterPanel } from './FilterPanel';
import { ResultGrid } from './ResultGrid';
import { SearchBar } from './SearchBar';
import { useFilterParams } from './useFilterParams';

/** Recipe search with filters and sorting. Needs a signed-in user. */
export function RecipeBrowser() {
  const { t } = useTranslation();
  const filters = useFilterParams();
  const [filtersOpen, setFiltersOpen] = useState(false);
  const query = useDebouncedValue(filters.params.toString(), 350);
  const results = useInfiniteQuery({
    queryKey: ['recipes', 'search', query],
    queryFn: ({ pageParam, signal }) => {
      const params = new URLSearchParams(query);
      if (pageParam) params.set('cursor', pageParam);
      return searchRecipes(params, signal);
    },
    initialPageParam: '',
    getNextPageParam: (page) => page.next_cursor ?? undefined,
  });
  const { formError } = useApiErrors(results.error);
  const recipes = results.data?.pages.flatMap((page) => page.items) ?? [];

  return (
    <div className="page py-4 sm:py-6">
      <section className="mb-6 flex flex-col gap-4 rounded-[2rem] bg-linear-to-br from-forest-dark via-forest to-[#2c6b4f] px-4 py-6 text-white shadow-soft sm:px-8 sm:py-8">
        <div>
          <h1 className="sm:text-5xl">{t('explore.title')}</h1>
          <p className="mt-1 text-mist sm:text-lg">{t('home.subtitle')}</p>
        </div>
        {/* The key resets the text box when the filters are cleared. */}
        <SearchBar key={filters.get('q')} filters={filters} />
      </section>
      <div className="grid items-start gap-6 lg:grid-cols-[19rem_minmax(0,1fr)]">
        <button
          type="button"
          className="button button--outline lg:hidden"
          aria-expanded={filtersOpen}
          aria-controls="filter-panel"
          onClick={() => setFiltersOpen((open) => !open)}
        >
          {t('explore.filters')} <span aria-hidden="true">{filtersOpen ? '▲' : '▼'}</span>
        </button>
        {/* On wide screens the filters stay in view and scroll on their own. */}
        <aside
          id="filter-panel"
          className={`${filtersOpen ? 'block' : 'hidden'} lg:sticky lg:top-22 lg:block lg:max-h-[calc(100vh-6.5rem)] lg:overflow-y-auto lg:rounded-3xl`}
          aria-label={t('explore.filters')}
        >
          <FilterPanel filters={filters} />
        </aside>
        <section aria-busy={results.isFetching} aria-label={t('explore.results')}>
          <div className="mb-4 sm:ml-auto sm:max-w-64">
            <FilterSelect
              filters={filters}
              name="sort"
              label={t('explore.sort')}
              options={SORTS.map((value) => ({ value, label: t(`explore.sorts.${value}`) }))}
            />
          </div>
          {formError && <Alert tone="error">{formError}</Alert>}
          {results.isPending && <p role="status">{t('common.loading')}</p>}
          {results.isSuccess && <ResultGrid recipes={recipes} />}
          {results.hasNextPage && (
            <button
              type="button"
              className="button mx-auto mt-8 flex"
              disabled={results.isFetchingNextPage}
              onClick={() => results.fetchNextPage()}
            >
              {t('explore.more')}
            </button>
          )}
        </section>
      </div>
    </div>
  );
}
