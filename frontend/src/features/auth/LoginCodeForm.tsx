import { useMutation } from '@tanstack/react-query';
import type { FormEvent } from 'react';
import { useTranslation } from 'react-i18next';

import { Alert } from '../../components/form/Alert';
import { TextField } from '../../components/form/Field';
import { formValue } from '../../components/form/formValue';
import { useApiErrors } from '../../lib/useApiErrors';
import { loginWithCode } from './api';
import type { LoginResult } from './types';

interface Props {
  challengeId: string;
  onResult: (result: LoginResult) => void;
  onRestart: () => void;
}

export function LoginCodeForm({ challengeId, onResult, onRestart }: Props) {
  const { t } = useTranslation();
  const confirm = useMutation({
    mutationFn: (code: string) => loginWithCode(challengeId, code),
    onSuccess: onResult,
  });
  const { formError } = useApiErrors(confirm.error);

  function handleSubmit(event: FormEvent<HTMLFormElement>) {
    event.preventDefault();
    confirm.mutate(formValue(new FormData(event.currentTarget), 'code').trim());
  }

  return (
    <form className="form" onSubmit={handleSubmit}>
      {formError && <Alert tone="error">{formError}</Alert>}
      <TextField
        label={t('auth.code')}
        hint={t('auth.codeHint')}
        name="code"
        inputMode="numeric"
        autoComplete="one-time-code"
        pattern="\d{6}"
        maxLength={6}
        required
        autoFocus
      />
      <button type="submit" className="button" disabled={confirm.isPending}>
        {t('auth.confirmLogin')}
      </button>
      <button type="button" className="link-button" onClick={onRestart}>
        {t('auth.startAgain')}
      </button>
    </form>
  );
}
