import { useTranslation } from 'react-i18next';

import { RequiredMark } from '../../../components/form/RequiredMark';
import type { Rows, StepRow } from './useRows';

export function StepRows({
  rows,
  errorFor,
}: {
  rows: Rows<StepRow>;
  errorFor: (field: string) => string | undefined;
}) {
  const { t } = useTranslation();

  return (
    <fieldset className="flex flex-col gap-2">
      <legend className="mb-2 font-bold">
        {t('recipe.method')}
        <RequiredMark />
      </legend>
      <ol className="flex flex-col gap-3">
        {rows.items.map((row, index) => {
          const field = `step_${row.key}`;
          const error = errorFor(field);
          return (
            <li key={row.key}>
              <div className="flex gap-2">
                <span
                  className="mt-1.5 grid size-8 shrink-0 place-items-center rounded-full bg-forest text-sm font-bold text-white"
                  aria-hidden="true"
                >
                  {index + 1}
                </span>
                <textarea
                  className="input"
                  name={field}
                  value={row.text}
                  rows={2}
                  maxLength={1000}
                  required={index === 0}
                  aria-invalid={Boolean(error)}
                  aria-describedby={error ? `${field}-error` : undefined}
                  aria-label={t('editor.step', { number: index + 1 })}
                  onChange={(event) => rows.change(row.key, { text: event.target.value })}
                />
                <button
                  type="button"
                  className="w-10 shrink-0 rounded-xl bg-peach text-xl text-tomato-dark disabled:cursor-default disabled:opacity-40"
                  disabled={rows.items.length === 1}
                  aria-label={t('editor.removeStep', { number: index + 1 })}
                  onClick={() => rows.remove(row.key)}
                >
                  ×
                </button>
              </div>
              {error && (
                <p id={`${field}-error`} className="field__error pl-10">
                  {error}
                </p>
              )}
            </li>
          );
        })}
      </ol>
      <button type="button" className="link-button self-start font-bold" onClick={rows.add}>
        + {t('editor.addStep')}
      </button>
    </fieldset>
  );
}
