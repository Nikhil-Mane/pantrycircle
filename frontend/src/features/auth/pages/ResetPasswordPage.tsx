import { useMutation } from '@tanstack/react-query';
import { useState, type FormEvent } from 'react';
import { useTranslation } from 'react-i18next';
import { Link } from 'react-router';

import { Alert } from '../../../components/form/Alert';
import { formValue } from '../../../components/form/formValue';
import { useApiErrors } from '../../../lib/useApiErrors';
import { resetPassword } from '../api';
import { checkNewPassword, type PasswordProblem } from '../checkNewPassword';
import { NewPasswordFields } from '../NewPasswordFields';
import { useLinkToken } from '../useLinkToken';
import { useSetCurrentUser } from '../useCurrentUser';

export function ResetPasswordPage() {
  const { t } = useTranslation();
  const token = useLinkToken();
  const setCurrentUser = useSetCurrentUser();
  const [passwordProblem, setPasswordProblem] = useState<PasswordProblem>(null);
  const reset = useMutation({
    mutationFn: (password: string) => resetPassword(token ?? '', password),
    // The server ends every session after a reset.
    onSuccess: () => setCurrentUser(null),
  });
  const { formError, fieldError } = useApiErrors(reset.error);

  function handleSubmit(event: FormEvent<HTMLFormElement>) {
    event.preventDefault();
    const form = new FormData(event.currentTarget);
    const problem = checkNewPassword(form);
    setPasswordProblem(problem);
    if (!problem) reset.mutate(formValue(form, 'password'));
  }

  return (
    <section className="form-card">
      <h1>{t('auth.resetTitle')}</h1>
      {reset.isSuccess ? (
        <Alert tone="success">{t('auth.resetDone')}</Alert>
      ) : !token ? (
        <Alert tone="error">{t('errors.invalid_token')}</Alert>
      ) : (
        <form className="form" onSubmit={handleSubmit}>
          {formError && <Alert tone="error">{formError}</Alert>}
          <NewPasswordFields
            passwordError={
              passwordProblem === 'rules' ? t('fieldErrors.password') : fieldError('password')
            }
            confirmError={passwordProblem === 'mismatch' ? t('fieldErrors.mismatch') : undefined}
          />
          <button type="submit" className="button" disabled={reset.isPending}>
            {t('auth.savePassword')}
          </button>
        </form>
      )}
      <p className="form-links">
        <Link to="/login">{t('auth.goToLogin')}</Link>
        <Link to="/forgot-password">{t('auth.requestNewLink')}</Link>
      </p>
    </section>
  );
}
