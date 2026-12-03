import { useMutation } from '@tanstack/react-query';
import type { FormEvent } from 'react';
import { useTranslation } from 'react-i18next';
import { Link } from 'react-router';

import { Alert } from '../../../components/form/Alert';
import { TextField } from '../../../components/form/Field';
import { formValue } from '../../../components/form/formValue';
import { useApiErrors } from '../../../lib/useApiErrors';
import { forgotPassword, resendVerification } from '../api';

const VARIANTS = {
  resetPassword: { send: forgotPassword, title: 'auth.forgotPassword', done: 'auth.resetSent' },
  verification: { send: resendVerification, title: 'auth.resend', done: 'auth.verificationSent' },
} as const;

/** Asks for an email address. The reply never says whether an account exists. */
export function EmailRequestPage({ variant }: { variant: keyof typeof VARIANTS }) {
  const { t } = useTranslation();
  const { send, title, done } = VARIANTS[variant];
  const request = useMutation({ mutationFn: send });
  const { formError, fieldError } = useApiErrors(request.error);

  function handleSubmit(event: FormEvent<HTMLFormElement>) {
    event.preventDefault();
    request.mutate(formValue(new FormData(event.currentTarget), 'email'));
  }

  return (
    <section className="form-card">
      <h1>{t(title)}</h1>
      <form className="form" onSubmit={handleSubmit}>
        {formError && <Alert tone="error">{formError}</Alert>}
        {request.isSuccess && <Alert tone="success">{t(done)}</Alert>}
        <TextField
          label={t('auth.email')}
          error={fieldError('email')}
          name="email"
          type="email"
          autoComplete="email"
          maxLength={254}
          required
        />
        <button type="submit" className="button" disabled={request.isPending}>
          {t('auth.sendLink')}
        </button>
      </form>
      <p className="form-links">
        <Link to="/login">{t('auth.goToLogin')}</Link>
      </p>
    </section>
  );
}
