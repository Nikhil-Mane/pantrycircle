import { useId } from 'react';
import { useTranslation } from 'react-i18next';

import { SelectField } from '../../../components/form/Field';
import type { FilterParams } from './useFilterParams';

interface SliderProps {
  filters: FilterParams;
  name: string;
  label: string;
  min: number;
  max: number;
  step: number;
  /** For a "no more than" filter the slider rests at its highest value, which means "any". */
  limit: 'max' | 'min';
  format: (value: number) => string;
}

export function FilterSlider({ filters, name, label, min, max, step, limit, format }: SliderProps) {
  const { t } = useTranslation();
  const id = useId();
  const resting = limit === 'max' ? max : min;
  const value = filters.get(name) ? Number(filters.get(name)) : resting;
  const text = value === resting ? t('explore.any') : format(value);

  return (
    <div className="flex flex-col gap-1">
      <label htmlFor={id}>
        {label}: <strong>{text}</strong>
      </label>
      <input
        id={id}
        type="range"
        className="w-full"
        min={min}
        max={max}
        step={step}
        value={value}
        aria-valuetext={text}
        onChange={(event) => {
          const next = Number(event.target.value);
          filters.set(name, next === resting ? '' : String(next));
        }}
      />
    </div>
  );
}

export function FilterSelect({
  filters,
  name,
  label,
  options,
  anyLabel,
}: {
  filters: FilterParams;
  name: string;
  label: string;
  options: { value: string; label: string }[];
  /** Omit when the filter always has a value. */
  anyLabel?: string;
}) {
  return (
    <SelectField
      label={label}
      value={filters.get(name) || (anyLabel ? '' : options[0]?.value)}
      onChange={(event) => filters.set(name, event.target.value)}
    >
      {anyLabel && <option value="">{anyLabel}</option>}
      {options.map((option) => (
        <option key={option.value} value={option.value}>
          {option.label}
        </option>
      ))}
    </SelectField>
  );
}
