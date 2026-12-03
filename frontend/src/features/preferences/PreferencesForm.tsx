import { useMutation, useQuery, useQueryClient } from '@tanstack/react-query';
import type { FormEvent } from 'react';
import { useTranslation } from 'react-i18next';

import { Alert } from '../../components/form/Alert';
import { Checkbox } from '../../components/form/Checkbox';
import { SelectField, TextField } from '../../components/form/Field';
import { formValue } from '../../components/form/formValue';
import { useApiErrors } from '../../lib/useApiErrors';
import { CUISINES, DIETS } from '../recipes/types';
import { fetchPreferences, savePreferences, type Preferences } from './api';

const QUERY_KEY = ['preferences'];

function readForm(form: FormData): Preferences {
  const optional = (name: string) => {
    const value = formValue(form, name);
    return value === '' ? null : Number(value);
  };
  return {
    diet: formValue(form, 'diet') as Preferences['diet'],
    cuisines: form.getAll('cuisines') as Preferences['cuisines'],
    max_calories: optional('max_calories'),
    min_protein_grams: optional('min_protein_grams'),
  };
}

/** Food preferences, used by the "Recommended" sort on Explore. */
export function PreferencesForm() {
  const { t } = useTranslation();
  const queryClient = useQueryClient();
  const current = useQuery({
    queryKey: QUERY_KEY,
    queryFn: ({ signal }) => fetchPreferences(signal),
  });
  const save = useMutation({
    mutationFn: savePreferences,
    onSuccess: (saved) => {
      queryClient.setQueryData(QUERY_KEY, saved);
      void queryClient.invalidateQueries({ queryKey: ['recipes'] });
    },
  });
  const { formError } = useApiErrors(current.error ?? save.error);

  function handleSubmit(event: FormEvent<HTMLFormElement>) {
    event.preventDefault();
    save.mutate(readForm(new FormData(event.currentTarget)));
  }

  if (current.isPending) return <p role="status">{t('common.loading')}</p>;
  if (current.isError) return <Alert tone="error">{formError}</Alert>;
  const preferences = current.data;

  return (
    <form className="form" onSubmit={handleSubmit}>
      <p className="field__hint">{t('preferences.hint')}</p>
      {formError && <Alert tone="error">{formError}</Alert>}
      {save.isSuccess && <Alert tone="success">{t('common.saved')}</Alert>}
      <SelectField label={t('explore.diet')} name="diet" defaultValue={preferences.diet}>
        {DIETS.map((diet) => (
          <option key={diet} value={diet}>
            {t(`diets.${diet}`)}
          </option>
        ))}
      </SelectField>
      <fieldset className="grid grid-cols-[repeat(auto-fill,minmax(10rem,1fr))] gap-2">
        <legend className="mb-2 font-bold">{t('preferences.cuisines')}</legend>
        {CUISINES.map((cuisine) => (
          <Checkbox
            key={cuisine}
            label={t(`cuisines.${cuisine}`)}
            name="cuisines"
            value={cuisine}
            defaultChecked={preferences.cuisines.includes(cuisine)}
          />
        ))}
      </fieldset>
      <div className="form-row">
        <TextField
          label={t('explore.maxCalories')}
          name="max_calories"
          type="number"
          min={1}
          max={10000}
          defaultValue={preferences.max_calories ?? ''}
        />
        <TextField
          label={t('explore.minProtein')}
          name="min_protein_grams"
          type="number"
          min={0}
          max={1000}
          defaultValue={preferences.min_protein_grams ?? ''}
        />
      </div>
      <button type="submit" className="button" disabled={save.isPending}>
        {t('preferences.save')}
      </button>
    </form>
  );
}
