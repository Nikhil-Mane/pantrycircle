import { useTranslation } from 'react-i18next';

import { SelectField, TextAreaField } from '../../components/form/Field';
import { GENDERS, type OwnProfile } from '../auth/types';

/** Details nobody has to give. They are added on the edit profile page. */
export function OptionalDetailsFields({
  defaults,
  fieldError,
}: {
  defaults: OwnProfile;
  fieldError: (field: string) => string | undefined;
}) {
  const { t } = useTranslation();

  return (
    <>
      <SelectField label={t('profile.gender')} name="gender" defaultValue={defaults.gender ?? ''}>
        <option value="">{t('profile.genders.none')}</option>
        {GENDERS.map((gender) => (
          <option key={gender} value={gender}>
            {t(`profile.genders.${gender}`)}
          </option>
        ))}
      </SelectField>
      <TextAreaField
        label={t('profile.bio')}
        error={fieldError('bio')}
        name="bio"
        defaultValue={defaults.bio}
        maxLength={300}
        rows={3}
      />
    </>
  );
}
