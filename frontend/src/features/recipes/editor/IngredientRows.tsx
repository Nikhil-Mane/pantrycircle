import { useTranslation } from 'react-i18next';

import { RequiredMark } from '../../../components/form/RequiredMark';
import type { IngredientRow } from './useRows';
import type { Rows } from './useRows';

export function IngredientRows({
  rows,
  errorFor,
}: {
  rows: Rows<IngredientRow>;
  errorFor: (field: string) => string | undefined;
}) {
  const { t } = useTranslation();

  return (
    <fieldset className="flex flex-col gap-2">
      <legend className="mb-2 font-bold">
        {t('recipe.ingredients')}
        <RequiredMark />
      </legend>
      {rows.items.map((row, index) => {
        const number = index + 1;
        const field = `ingredient_${row.key}`;
        const error = errorFor(field);
        return (
          <div key={row.key}>
            <div className="grid grid-cols-[minmax(0,1fr)_minmax(0,1fr)_auto] gap-1.5 sm:grid-cols-[minmax(0,3fr)_minmax(0,1fr)_minmax(0,1fr)_auto]">
              <input
                name={field}
                className="input col-span-3 sm:col-span-1"
                value={row.name}
                maxLength={60}
                // One ingredient is needed. Other rows need a name once they have details.
                required={index === 0 || Boolean(row.quantity || row.unit)}
                aria-invalid={Boolean(error)}
                aria-describedby={error ? `${field}-error` : undefined}
                placeholder={`${t('editor.ingredientName')}${index === 0 ? ' *' : ''}`}
                aria-label={`${t('editor.ingredientName')} ${number}`}
                onChange={(event) => rows.change(row.key, { name: event.target.value })}
              />
              <input
                className="input"
                value={row.quantity}
                maxLength={20}
                placeholder={t('editor.quantity')}
                aria-label={`${t('editor.quantity')} ${number}`}
                onChange={(event) => rows.change(row.key, { quantity: event.target.value })}
              />
              <input
                className="input"
                value={row.unit}
                maxLength={20}
                placeholder={t('editor.unit')}
                aria-label={`${t('editor.unit')} ${number}`}
                onChange={(event) => rows.change(row.key, { unit: event.target.value })}
              />
              <button
                type="button"
                className="w-10 rounded-xl bg-peach text-xl text-tomato-dark disabled:cursor-default disabled:opacity-40"
                disabled={rows.items.length === 1}
                aria-label={t('common.removeItem', { item: row.name || String(number) })}
                onClick={() => rows.remove(row.key)}
              >
                ×
              </button>
            </div>
            {error && (
              <p id={`${field}-error`} className="field__error">
                {error}
              </p>
            )}
          </div>
        );
      })}
      <button type="button" className="link-button self-start font-bold" onClick={rows.add}>
        + {t('editor.addIngredient')}
      </button>
    </fieldset>
  );
}
