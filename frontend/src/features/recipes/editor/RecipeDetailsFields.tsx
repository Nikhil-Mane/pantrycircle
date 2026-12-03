import { useTranslation } from 'react-i18next';

import { SelectField, TextAreaField, TextField } from '../../../components/form/Field';
import { COURSES, CUISINES, RECIPE_KINDS, STAR_VALUES, type RecipeDetail } from '../types';
import { useFormatters } from '../useFormatters';

const NUMBER_FIELDS = [
  { name: 'total_minutes', label: 'editor.totalMinutes', min: 1, max: 2880, step: 1 },
  { name: 'servings', label: 'recipe.servings', min: 1, max: 100, step: 1 },
  { name: 'calories', label: 'editor.calories', min: 0, max: 10000, step: 1, optional: true },
  { name: 'protein_grams', label: 'editor.protein', min: 0, max: 1000, step: 1, optional: true },
  { name: 'cost_amount', label: 'editor.cost', min: 0, max: 100000, step: 0.01, optional: true },
] as const;

export function RecipeDetailsFields({
  recipe,
  errorFor,
}: {
  recipe?: RecipeDetail;
  errorFor: (field: string) => string | undefined;
}) {
  const { t } = useTranslation();
  const format = useFormatters();
  const selects = [
    { name: 'kind', label: 'editor.kind', group: 'recipe.kinds', values: RECIPE_KINDS },
    { name: 'cuisine', label: 'recipe.cuisine', group: 'cuisines', values: CUISINES },
    { name: 'course', label: 'recipe.course', group: 'courses', values: COURSES },
  ] as const;
  const initial = { ...recipe, kind: recipe?.diet.kind };

  return (
    <>
      <TextField
        label={t('editor.title')}
        error={errorFor('title')}
        name="title"
        defaultValue={recipe?.title}
        minLength={3}
        maxLength={120}
        required
      />
      <TextAreaField
        label={t('editor.description')}
        error={errorFor('description')}
        name="description"
        defaultValue={recipe?.description}
        maxLength={500}
        rows={2}
      />
      <div className="form-row">
        {selects.map((select) => (
          <SelectField
            key={select.name}
            label={t(select.label)}
            error={errorFor(select.name)}
            name={select.name}
            defaultValue={initial[select.name] ?? ''}
            required
          >
            <option value="" disabled>
              {t('editor.choose')}
            </option>
            {select.values.map((value) => (
              <option key={value} value={value}>
                {t(`${select.group}.${value}`)}
              </option>
            ))}
          </SelectField>
        ))}
      </div>
      <div className="form-row">
        {NUMBER_FIELDS.map((field) => (
          <TextField
            key={field.name}
            label={t(field.label)}
            error={errorFor(field.name)}
            name={field.name}
            type="number"
            inputMode="decimal"
            min={field.min}
            max={field.max}
            step={field.step}
            defaultValue={recipe?.[field.name] ?? ''}
            required={!('optional' in field)}
          />
        ))}
        <SelectField
          label={t('recipe.difficulty')}
          name="difficulty"
          defaultValue={String(recipe?.difficulty ?? 2)}
        >
          {STAR_VALUES.map((value) => (
            <option key={value} value={value}>
              {format.stars(value)}
            </option>
          ))}
        </SelectField>
      </div>
    </>
  );
}
