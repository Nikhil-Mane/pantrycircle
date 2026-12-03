import { useId } from 'react';
import { useTranslation } from 'react-i18next';

const SCORES = [1, 2, 3, 4, 5];

/** Five radio buttons shown as stars, so keyboards and screen readers work as usual. */
export function StarInput({
  value,
  disabled,
  onChange,
}: {
  value: number | null;
  disabled?: boolean;
  onChange: (score: number) => void;
}) {
  const { t } = useTranslation();
  const name = useId();

  return (
    <fieldset className="flex items-center gap-0.5" disabled={disabled}>
      <legend className="float-left mr-2 text-sm font-semibold">{t('social.yourRating')}</legend>
      {SCORES.map((score) => (
        <label
          key={score}
          className={`relative cursor-pointer text-3xl leading-none transition focus-within:outline-3 focus-within:outline-saffron hover:scale-110 ${
            value && score <= value ? 'text-star' : 'text-control'
          }`}
        >
          <input
            type="radio"
            className="sr-only"
            name={name}
            checked={value === score}
            onChange={() => onChange(score)}
          />
          <span aria-hidden="true">★</span>
          <span className="sr-only">{t('social.starCount', { count: score })}</span>
        </label>
      ))}
    </fieldset>
  );
}
