import { useMutation } from '@tanstack/react-query';
import type { FormEvent } from 'react';
import { useTranslation } from 'react-i18next';

import { Alert } from '../../components/form/Alert';
import { formValue } from '../../components/form/formValue';
import { PasswordField } from '../../components/form/PasswordField';
import { useApiErrors } from '../../lib/useApiErrors';
import { setTwoFactor } from '../auth/api';
import type { OwnProfile } from '../auth/types';
import { useSetCurrentUser } from '../auth/useCurrentUser';

export function TwoFactorForm({ user }: { user: OwnProfile }) {
  const { t } = useTranslation();
  const setCurrentUser = useSetCurrentUser();
  const toggle = useMutation({
    mutationFn: (password: string) => setTwoFactor(!user.two_factor_enabled, password),
    onSuccess: setCurrentUser,
  });
  const { formError, fieldError } = useApiErrors(toggle.error);

  function handleSubmit(event: FormEvent<HTMLFormElement>) {
    event.preventDefault();
    const form = event.currentTarget;
    toggle.mutate(formValue(new FormData(form), 'password'));
    form.reset();
  }

  return (
    <form className="form" onSubmit={handleSubmit}>
      <p>{user.two_factor_enabled ? t('profile.twoFactor.on') : t('profile.twoFactor.off')}</p>
      {formError && <Alert tone="error">{formError}</Alert>}
      <PasswordField
        label={t('auth.password')}
        hint={t('profile.twoFactor.passwordHint')}
        error={fieldError('password')}
        name="password"
        autoComplete="current-password"
        maxLength={128}
        required
      />
      <button type="submit" className="button" disabled={toggle.isPending}>
        {user.two_factor_enabled ? t('profile.twoFactor.disable') : t('profile.twoFactor.enable')}
      </button>
    </form>
  );
}
