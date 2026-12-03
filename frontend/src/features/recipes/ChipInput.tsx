import { useQuery } from '@tanstack/react-query';
import { useId, useState, type KeyboardEvent } from 'react';
import { useTranslation } from 'react-i18next';

import { useDebouncedValue } from '../../lib/useDebouncedValue';
import { suggestNames } from './api';

interface Props {
  label: string;
  hint?: string;
  kind?: 'ingredients' | 'equipment';
  values: string[];
  maxLength?: number;
  onChange: (values: string[]) => void;
}

const normalise = (value: string) => value.trim().toLowerCase().replace(/\s+/g, ' ');

/** A list of short names, with suggestions from names already used in recipes. */
export function ChipInput({ label, hint, kind, values, maxLength = 60, onChange }: Props) {
  const { t } = useTranslation();
  const id = useId();
  const [draft, setDraft] = useState('');
  const query = useDebouncedValue(normalise(draft), 300);
  const suggestions = useQuery({
    queryKey: ['catalog', kind, query],
    queryFn: ({ signal }) => suggestNames(kind ?? 'ingredients', query, signal),
    enabled: Boolean(kind) && query.length > 0,
  });

  function add() {
    const name = normalise(draft);
    if (name && !values.includes(name)) onChange([...values, name]);
    setDraft('');
  }

  function handleKeyDown(event: KeyboardEvent<HTMLInputElement>) {
    if (event.key === 'Enter') {
      // Enter adds the item and must not submit the surrounding form.
      event.preventDefault();
      add();
    }
  }

  return (
    <div className="field">
      <label htmlFor={id}>{label}</label>
      <div className="flex gap-1.5">
        <input
          id={id}
          value={draft}
          maxLength={maxLength}
          list={`${id}-options`}
          onChange={(event) => setDraft(event.target.value)}
          onKeyDown={handleKeyDown}
          onBlur={add}
        />
        <button
          type="button"
          className="shrink-0 rounded-xl border-[1.5px] border-forest px-4 font-bold text-forest hover:bg-sage"
          onClick={add}
        >
          {t('common.add')}
        </button>
      </div>
      <datalist id={`${id}-options`}>
        {suggestions.data?.map((name) => (
          <option key={name} value={name} />
        ))}
      </datalist>
      {hint && <p className="field__hint">{hint}</p>}
      {values.length > 0 && (
        <ul className="flex flex-wrap gap-1.5">
          {values.map((value) => (
            <li key={value}>
              <button
                type="button"
                className="rounded-full bg-sage px-3 py-1 text-sm font-semibold text-forest-dark hover:bg-peach"
                aria-label={t('common.removeItem', { item: value })}
                onClick={() => onChange(values.filter((item) => item !== value))}
              >
                {value} <span aria-hidden="true">×</span>
              </button>
            </li>
          ))}
        </ul>
      )}
    </div>
  );
}
