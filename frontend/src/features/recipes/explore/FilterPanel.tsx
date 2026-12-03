import { useQuery } from '@tanstack/react-query';
import { useTranslation } from 'react-i18next';

import { Checkbox } from '../../../components/form/Checkbox';
import { fetchPopularTags } from '../api';
import { ChipInput } from '../ChipInput';
import { COURSES, CUISINES, DIETS, STAR_VALUES } from '../types';
import { useFormatters } from '../useFormatters';
import { FilterSelect, FilterSlider } from './FilterControls';
import { PantryFilters } from './PantryFilters';
import type { FilterParams } from './useFilterParams';

const MINUTES_PER_SPEED_STEP = 15;
const VIEW_THRESHOLDS = [1, 5, 10, 50, 100];
const RATING_THRESHOLDS = [2, 3, 4, 4.5];

export function FilterPanel({ filters }: { filters: FilterParams }) {
  const { t } = useTranslation();
  const format = useFormatters();
  const tags = useQuery({
    queryKey: ['popular-tags'],
    queryFn: ({ signal }) => fetchPopularTags(signal),
  });
  const any = t('explore.any');
  const options = (group: string, values: readonly string[]) =>
    values.map((value) => ({ value, label: t(`${group}.${value}`) }));
  // Speed is stored as stars, but people think in minutes: 5 stars is up to 15 minutes, and
  // each half star less allows 15 more. Half a star means "any time", so it is left out.
  const speedOptions = STAR_VALUES.filter((value) => value > 0.5)
    .reverse()
    .map((value) => ({
      value: String(value),
      label: t('explore.within', { count: ((5 - value) * 2 + 1) * MINUTES_PER_SPEED_STEP }),
    }));
  const starOptions = STAR_VALUES.map((value) => ({
    value: String(value),
    label: format.stars(value),
  }));

  return (
    <div className="flex flex-col gap-4 rounded-3xl bg-white p-5 shadow-soft ring-1 ring-line">
      <fieldset className="flex flex-wrap gap-1.5">
        <legend className="mb-1.5 font-bold">{t('explore.vegToggle')}</legend>
        {['', 'veg', 'non_veg'].map((value) => (
          <label key={value || 'all'} className="cursor-pointer">
            <input
              type="radio"
              className="peer sr-only"
              name="veg"
              checked={filters.get('veg') === value}
              onChange={() => filters.set('veg', value)}
            />
            <span className="block rounded-full border-[1.5px] border-forest px-4 py-1.5 font-bold transition peer-checked:bg-forest peer-checked:text-white peer-focus-visible:outline-3 peer-focus-visible:outline-saffron">
              {t(`explore.veg.${value || 'all'}`)}
            </span>
          </label>
        ))}
      </fieldset>
      <FilterSelect
        filters={filters}
        name="diet"
        label={t('explore.diet')}
        anyLabel={t('diets.any')}
        options={options('diets', DIETS.slice(1))}
      />

      <FilterSlider
        filters={filters}
        name="max_cost"
        label={t('explore.maxCost')}
        min={0}
        max={2000}
        step={50}
        limit="max"
        format={(value) => format.money(value, 'INR')}
      />
      <FilterSlider
        filters={filters}
        name="max_minutes"
        label={t('explore.maxTime')}
        min={15}
        max={240}
        step={15}
        limit="max"
        format={(value) => t('recipe.minutes', { count: value })}
      />
      <FilterSlider
        filters={filters}
        name="max_calories"
        label={t('explore.maxCalories')}
        min={100}
        max={2000}
        step={50}
        limit="max"
        format={(value) => t('recipe.kcal', { value })}
      />
      <FilterSlider
        filters={filters}
        name="min_protein"
        label={t('explore.minProtein')}
        min={0}
        max={100}
        step={5}
        limit="min"
        format={(value) => t('recipe.grams', { value })}
      />
      <FilterSelect
        filters={filters}
        name="min_speed"
        label={t('explore.minSpeed')}
        anyLabel={any}
        options={speedOptions}
      />
      <FilterSelect
        filters={filters}
        name="max_difficulty"
        label={t('explore.maxDifficulty')}
        anyLabel={any}
        options={starOptions}
      />
      <FilterSelect
        filters={filters}
        name="min_views"
        label={t('explore.popularity')}
        anyLabel={any}
        options={VIEW_THRESHOLDS.map((count) => ({
          value: String(count),
          label: t('explore.atLeastViews', { count }),
        }))}
      />
      <FilterSelect
        filters={filters}
        name="min_rating"
        label={t('explore.minRating')}
        anyLabel={any}
        options={RATING_THRESHOLDS.map((value) => ({
          value: String(value),
          label: format.stars(value),
        }))}
      />
      <FilterSelect
        filters={filters}
        name="cuisine"
        label={t('recipe.cuisine')}
        anyLabel={any}
        options={options('cuisines', CUISINES)}
      />
      <FilterSelect
        filters={filters}
        name="course"
        label={t('recipe.course')}
        anyLabel={any}
        options={options('courses', COURSES)}
      />
      <FilterSelect
        filters={filters}
        name="tag"
        label={t('explore.tag')}
        anyLabel={any}
        options={(tags.data ?? []).map((tag) => ({ value: tag, label: tag }))}
      />

      <ChipInput
        label={t('explore.contains')}
        kind="ingredients"
        values={filters.getAll('contains')}
        onChange={(values) => filters.setAll('contains', values)}
      />
      <PantryFilters filters={filters} />
      <ChipInput
        label={t('explore.myEquipment')}
        hint={t('explore.equipmentHint')}
        kind="equipment"
        values={filters.getAll('my_equipment')}
        onChange={(values) => filters.setAll('my_equipment', values)}
      />
      <Checkbox
        label={t('explore.onlyMyEquipment')}
        checked={filters.get('only_my_equipment') === 'true'}
        onChange={(event) => filters.set('only_my_equipment', event.target.checked ? 'true' : '')}
      />

      <button type="button" className="link-button" onClick={filters.clear}>
        {t('explore.clear')}
      </button>
    </div>
  );
}
