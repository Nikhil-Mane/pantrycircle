import { useTranslation } from 'react-i18next';

import { PasswordField } from '../../components/form/PasswordField';
import { MAX_PASSWORD_LENGTH } from './passwordRules';

export function NewPasswordFields({
  passwordError,
  confirmError,
}: {
  passwordError?: string;
  confirmError?: string;
}) {
  const { t } = useTranslation();

  return (
    <>
      <PasswordField
        label={t('auth.newPassword')}
        hint={t('fieldErrors.password')}
        error={passwordError}
        name="password"
        autoComplete="new-password"
        maxLength={MAX_PASSWORD_LENGTH}
        required
      />
      <PasswordField
        label={t('auth.confirmPassword')}
        error={confirmError}
        name="confirm_password"
        autoComplete="new-password"
        maxLength={MAX_PASSWORD_LENGTH}
        required
      />
    </>
  );
}
