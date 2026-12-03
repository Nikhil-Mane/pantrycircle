import { useTranslation } from 'react-i18next';

import { TextAreaField, TextField } from '../../components/form/Field';

export const MAX_PICTURE_BYTES = 5 * 1024 * 1024;

/** A picture and short bio can be given now, or added later on the edit profile page. */
export function OptionalSignUpFields({
  errorFor,
  pictureError,
}: {
  errorFor: (field: string) => string | undefined;
  pictureError?: string;
}) {
  const { t } = useTranslation();

  return (
    <div className="form-row">
      <TextField
        label={t('auth.pictureOptional')}
        hint={t('profile.pictureHint')}
        error={pictureError}
        name="picture"
        type="file"
        accept="image/jpeg,image/png,image/webp"
      />
      <TextAreaField
        label={t('auth.bioOptional')}
        error={errorFor('bio')}
        name="bio"
        maxLength={300}
        rows={3}
      />
    </div>
  );
}
