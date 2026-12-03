import { useMutation } from '@tanstack/react-query';
import { useState, type FormEvent } from 'react';
import { useTranslation } from 'react-i18next';

import { Alert } from '../../components/form/Alert';
import { TextField } from '../../components/form/Field';
import { useApiErrors } from '../../lib/useApiErrors';
import { banAccount } from './api';

/** Typing the username again replaces a pop-up and prevents deleting the wrong account. */
export function BanForm({ username, onDone }: { username: string; onDone: () => void }) {
  const { t } = useTranslation();
  const [confirmation, setConfirmation] = useState('');
  const ban = useMutation({
    mutationFn: () => banAccount(username, confirmation),
    onSuccess: onDone,
  });
  const { formError } = useApiErrors(ban.error);

  function handleSubmit(event: FormEvent) {
    event.preventDefault();
    ban.mutate();
  }

  return (
    <details className="w-full rounded-2xl border-[1.5px] border-tomato p-4">
      <summary className="font-bold text-tomato-dark">{t('admin.banTitle')}</summary>
      <form className="form mt-3" onSubmit={handleSubmit}>
        <p>{t('admin.banWarning')}</p>
        {formError && <Alert tone="error">{formError}</Alert>}
        <TextField
          label={t('admin.typeUsername', { username })}
          value={confirmation}
          autoComplete="off"
          onChange={(event) => setConfirmation(event.target.value)}
        />
        <button
          type="submit"
          className="button"
          disabled={confirmation.trim().toLowerCase() !== username || ban.isPending}
        >
          {t('admin.banConfirm')}
        </button>
      </form>
    </details>
  );
}
