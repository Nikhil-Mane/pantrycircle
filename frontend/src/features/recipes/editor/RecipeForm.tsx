import { useState, type FormEvent, type ReactNode } from 'react';
import { useTranslation } from 'react-i18next';

import { Alert } from '../../../components/form/Alert';
import { Checkbox } from '../../../components/form/Checkbox';
import { useFormCheck } from '../../../components/form/useFormCheck';
import { useApiErrors } from '../../../lib/useApiErrors';
import { ChipInput } from '../ChipInput';
import { DIET_TAGS, type DietTag, type RecipeDetail, type RecipeInput } from '../types';
import { IngredientRows } from './IngredientRows';
import { readRecipeForm } from './readRecipeForm';
import { RecipeDetailsFields } from './RecipeDetailsFields';
import { StepRows } from './StepRows';
import { newIngredient, newStep, useRows } from './useRows';

interface Props {
  recipe?: RecipeDetail;
  isSaving: boolean;
  error: unknown;
  submitLabel: string;
  onSubmit: (input: RecipeInput) => void;
  children?: ReactNode;
}

const isDietTag = (tag: string): tag is DietTag => (DIET_TAGS as readonly string[]).includes(tag);

export function RecipeForm({ recipe, isSaving, error, submitLabel, onSubmit, children }: Props) {
  const { t } = useTranslation();
  const { formError, fieldError } = useApiErrors(error);
  const { formRef, hasProblems, validate, recheck, messageFor } = useFormCheck(error);
  const errorFor = (field: string) => messageFor(field) ?? fieldError(field);
  const ingredients = useRows(
    () => recipe?.ingredients.map(newIngredient) ?? [newIngredient()],
    () => newIngredient(),
  );
  const steps = useRows(
    () => recipe?.steps.map(newStep) ?? [newStep()],
    () => newStep(),
  );
  const [equipment, setEquipment] = useState(recipe?.equipment ?? []);
  const [tags, setTags] = useState(recipe?.tags.filter((tag) => !isDietTag(tag)) ?? []);
  const [dietTags, setDietTags] = useState<DietTag[]>(recipe?.tags.filter(isDietTag) ?? []);

  function handleSubmit(event: FormEvent<HTMLFormElement>) {
    event.preventDefault();
    if (!validate(event.currentTarget)) return;
    onSubmit({
      ...readRecipeForm(new FormData(event.currentTarget)),
      // Extra rows that were left empty are ignored.
      ingredients: ingredients.items
        .filter((row) => row.name.trim())
        .map(({ name, quantity, unit }) => ({ name, quantity, unit })),
      steps: steps.items.map((step) => step.text).filter((text) => text.trim()),
      equipment,
      tags,
      diet_tags: dietTags,
    });
  }

  return (
    <form ref={formRef} className="form" noValidate onSubmit={handleSubmit} onInput={recheck}>
      <p>{t('auth.allRequired')}</p>
      <RecipeDetailsFields recipe={recipe} errorFor={errorFor} />
      <fieldset className="flex flex-wrap items-center gap-x-6 gap-y-2">
        <legend className="mb-2 font-bold">{t('editor.dietTags')}</legend>
        {DIET_TAGS.map((tag) => (
          <Checkbox
            key={tag}
            label={t(`diets.${tag}`)}
            checked={dietTags.includes(tag)}
            onChange={(event) =>
              setDietTags((current) =>
                event.target.checked ? [...current, tag] : current.filter((item) => item !== tag),
              )
            }
          />
        ))}
        <p className="field__hint w-full">{t('editor.dietTagsHint')}</p>
      </fieldset>
      <IngredientRows rows={ingredients} errorFor={messageFor} />
      <ChipInput
        label={t('recipe.equipment')}
        hint={t('editor.chipHint')}
        kind="equipment"
        values={equipment}
        onChange={setEquipment}
      />
      <StepRows rows={steps} errorFor={messageFor} />
      <ChipInput
        label={t('editor.tags')}
        hint={t('editor.chipHint')}
        maxLength={30}
        values={tags}
        onChange={setTags}
      />
      {children}
      {hasProblems && <Alert tone="error">{t('fieldErrors.summary')}</Alert>}
      {formError && <Alert tone="error">{formError}</Alert>}
      <button type="submit" className="button text-lg" disabled={isSaving}>
        {isSaving ? t('editor.saving') : submitLabel}
      </button>
    </form>
  );
}
