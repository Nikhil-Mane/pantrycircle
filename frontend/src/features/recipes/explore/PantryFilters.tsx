import { useTranslation } from 'react-i18next';

import { Checkbox } from '../../../components/form/Checkbox';
import { ChipInput } from '../ChipInput';
import type { FilterParams } from './useFilterParams';

export function PantryFilters({ filters }: { filters: FilterParams }) {
  const { t } = useTranslation();

  return (
    <>
      <ChipInput
        label={t('explore.pantry')}
        hint={t('explore.pantryHint')}
        kind="ingredients"
        values={filters.getAll('pantry')}
        onChange={(values) => filters.setAll('pantry', values)}
      />
      <Checkbox
        label={t('explore.cookWithPantry')}
        checked={filters.get('cook_with_pantry') === 'true'}
        onChange={(event) => filters.set('cook_with_pantry', event.target.checked ? 'true' : '')}
      />
    </>
  );
}
