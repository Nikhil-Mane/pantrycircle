import { useState, type FormEvent } from 'react';
import { useTranslation } from 'react-i18next';

import { Checkbox } from '../../../components/form/Checkbox';
import type { FilterParams } from './useFilterParams';

const SCOPES = ['title', 'creator', 'type'] as const;

export function SearchBar({ filters }: { filters: FilterParams }) {
  const { t } = useTranslation();
  const [keyword, setKeyword] = useState(filters.get('q'));
  const chosen = filters.getAll('scope');
  // No stored choice means every scope is searched.
  const active: string[] = chosen.length ? chosen : [...SCOPES];

  function handleSubmit(event: FormEvent) {
    event.preventDefault();
    filters.set('q', keyword.trim());
  }

  function toggle(scope: string, checked: boolean) {
    const next = checked ? [...active, scope] : active.filter((item) => item !== scope);
    // At least one scope stays selected.
    if (next.length) filters.setAll('scope', next.length === SCOPES.length ? [] : next);
  }

  return (
    <form className="flex w-full flex-col gap-3" role="search" onSubmit={handleSubmit}>
      <div className="flex flex-col gap-2 rounded-3xl bg-white p-2 shadow-lift sm:flex-row sm:rounded-full">
        <input
          type="search"
          className="min-w-0 flex-1 rounded-full bg-transparent px-5 py-3 text-ink"
          value={keyword}
          maxLength={100}
          placeholder={t('explore.placeholder')}
          aria-label={t('explore.placeholder')}
          onChange={(event) => setKeyword(event.target.value)}
        />
        <button type="submit" className="button px-8">
          {t('explore.search')}
        </button>
      </div>
      <fieldset className="flex flex-wrap items-center gap-x-5 gap-y-2 text-sm [&_input]:accent-saffron">
        <legend className="float-left mr-5 font-bold">{t('explore.searchIn')}</legend>
        {SCOPES.map((scope) => (
          <Checkbox
            key={scope}
            label={t(`explore.scopes.${scope}`)}
            checked={active.includes(scope)}
            onChange={(event) => toggle(scope, event.target.checked)}
          />
        ))}
      </fieldset>
    </form>
  );
}
