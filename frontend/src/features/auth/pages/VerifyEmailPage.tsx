import { useMutation } from '@tanstack/react-query';
import { useTranslation } from 'react-i18next';
import { Link } from 'react-router';

import { Alert } from '../../../components/form/Alert';
import { useApiErrors } from '../../../lib/useApiErrors';
import { verifyEmail } from '../api';
import { useLinkToken } from '../useLinkToken';

export function VerifyEmailPage() {
  const { t } = useTranslation();
  const token = useLinkToken();
  const verify = useMutation({ mutationFn: verifyEmail });
  const { formError } = useApiErrors(verify.error);

  return (
    <section className="form-card">
      <h1>{t('auth.verifyTitle')}</h1>
      <div className="form">
        {!token && <Alert tone="error">{t('errors.invalid_token')}</Alert>}
        {formError && <Alert tone="error">{formError}</Alert>}
        {verify.isSuccess ? (
          <Alert tone="success">{t('auth.verified')}</Alert>
        ) : (
          // A button, because email scanners that open links must not use up the token.
          token && (
            <button
              type="button"
              className="button"
              disabled={verify.isPending}
              onClick={() => verify.mutate(token)}
            >
              {t('auth.activate')}
            </button>
          )
        )}
      </div>
      <p className="form-links">
        <Link to="/login">{t('auth.goToLogin')}</Link>
        {!verify.isSuccess && <Link to="/resend-verification">{t('auth.resend')}</Link>}
      </p>
    </section>
  );
}
