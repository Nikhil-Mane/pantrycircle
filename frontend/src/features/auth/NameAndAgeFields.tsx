import { useTranslation } from 'react-i18next';

import { TextField } from '../../components/form/Field';
import type { PublicProfile } from './types';

/** The required personal details, shared by sign-up and profile editing. */
export function NameAndAgeFields({
  defaults = {},
  fieldError,
}: {
  defaults?: Partial<PublicProfile>;
  fieldError: (field: string) => string | undefined;
}) {
  const { t } = useTranslation();

  return (
    <>
      <div className="form-row">
        <TextField
          label={t('profile.firstName')}
          error={fieldError('first_name')}
          name="first_name"
          autoComplete="given-name"
          defaultValue={defaults.first_name}
          maxLength={50}
          required
        />
        <TextField
          label={t('profile.lastName')}
          error={fieldError('last_name')}
          name="last_name"
          autoComplete="family-name"
          defaultValue={defaults.last_name}
          maxLength={50}
          required
        />
      </div>
      <TextField
        label={t('profile.age')}
        error={fieldError('age')}
        name="age"
        type="number"
        inputMode="numeric"
        defaultValue={defaults.age}
        min={13}
        max={120}
        required
      />
    </>
  );
}
