import { useMutation } from '@tanstack/react-query';
import type { FormEvent } from 'react';
import { useTranslation } from 'react-i18next';
import { Link } from 'react-router';

import { Alert } from '../../components/form/Alert';
import { Checkbox } from '../../components/form/Checkbox';
import { TextField } from '../../components/form/Field';
import { formValue } from '../../components/form/formValue';
import { PasswordField } from '../../components/form/PasswordField';
import { ApiError } from '../../lib/apiClient';
import { useApiErrors } from '../../lib/useApiErrors';
import { login } from './api';
import type { LoginResult } from './types';

export function LoginForm({ onResult }: { onResult: (result: LoginResult) => void }) {
  const { t } = useTranslation();
  const signIn = useMutation({ mutationFn: login, onSuccess: onResult });
  const { formError } = useApiErrors(signIn.error);
  const needsVerification =
    signIn.error instanceof ApiError && signIn.error.code === 'email_not_verified';

  function handleSubmit(event: FormEvent<HTMLFormElement>) {
    event.preventDefault();
    const form = new FormData(event.currentTarget);
    signIn.mutate({
      identifier: formValue(form, 'identifier'),
      password: formValue(form, 'password'),
      remember_device: form.has('remember_device'),
    });
  }

  return (
    <>
      <form className="form" onSubmit={handleSubmit}>
        {formError && <Alert tone="error">{formError}</Alert>}
        {needsVerification && <Link to="/resend-verification">{t('auth.resend')}</Link>}
        <TextField
          label={t('auth.identifier')}
          hint={t('auth.identifierHint')}
          name="identifier"
          autoComplete="username"
          maxLength={254}
          required
        />
        <PasswordField
          label={t('auth.password')}
          name="password"
          autoComplete="current-password"
          maxLength={128}
          required
        />
        <Checkbox label={t('auth.remember')} name="remember_device" />
        <button type="submit" className="button" disabled={signIn.isPending}>
          {t('auth.login')}
        </button>
      </form>
      <p className="form-links">
        <Link to="/forgot-password">{t('auth.forgotPassword')}</Link>
        <Link to="/signup">{t('auth.noAccount')}</Link>
      </p>
    </>
  );
}
