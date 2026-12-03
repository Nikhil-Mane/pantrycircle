import { useMutation } from '@tanstack/react-query';
import { useTranslation } from 'react-i18next';

import { Alert } from '../../components/form/Alert';
import { useApiErrors } from '../../lib/useApiErrors';
import { resendVerification } from './api';

export function ResendVerification({ email }: { email: string }) {
  const { t } = useTranslation();
  const resend = useMutation({ mutationFn: resendVerification });
  const { formError } = useApiErrors(resend.error);

  return (
    <div className="form">
      {formError && <Alert tone="error">{formError}</Alert>}
      {resend.isSuccess && <Alert tone="success">{t('auth.verificationSent')}</Alert>}
      <button
        type="button"
        className="button"
        disabled={resend.isPending}
        onClick={() => resend.mutate(email)}
      >
        {t('auth.resend')}
      </button>
    </div>
  );
}
