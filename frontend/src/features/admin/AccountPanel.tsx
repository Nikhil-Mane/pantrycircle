import { useQuery, useQueryClient } from '@tanstack/react-query';
import { useRef, useState, type FormEvent } from 'react';
import { useTranslation } from 'react-i18next';

import { Alert } from '../../components/form/Alert';
import { TextField } from '../../components/form/Field';
import { formValue } from '../../components/form/formValue';
import { ApiError } from '../../lib/apiClient';
import { useApiErrors } from '../../lib/useApiErrors';
import { AccountDetails } from './AccountDetails';
import { fetchAccount } from './api';

export function AccountPanel() {
  const { t } = useTranslation();
  const queryClient = useQueryClient();
  const [username, setUsername] = useState('');
  const [bannedName, setBannedName] = useState('');
  const account = useQuery({
    queryKey: ['admin', 'account', username],
    queryFn: ({ signal }) => fetchAccount(username, signal),
    enabled: username !== '',
    retry: false,
  });
  const { formError } = useApiErrors(account.error);
  const formRef = useRef<HTMLFormElement>(null);

  function handleSubmit(event: FormEvent<HTMLFormElement>) {
    event.preventDefault();
    setBannedName('');
    setUsername(formValue(new FormData(event.currentTarget), 'username').trim().toLowerCase());
  }

  /** Clears the deleted account's details, so nothing about it stays on screen. */
  function handleBanned(name: string) {
    setBannedName(name);
    setUsername('');
    formRef.current?.reset();
    queryClient.removeQueries({ queryKey: ['admin', 'account', name] });
    void queryClient.invalidateQueries({ queryKey: ['admin', 'queue'] });
  }

  // A plain "not found" is explained in words that fit an account search.
  const message =
    account.error instanceof ApiError && account.error.code === 'not_found'
      ? t('admin.noAccount')
      : formError;

  return (
    <section className="card flex flex-col gap-4 wrap-anywhere" aria-labelledby="accounts-title">
      <h2 id="accounts-title">{t('admin.accounts')}</h2>
      <form ref={formRef} className="form" onSubmit={handleSubmit}>
        <TextField label={t('auth.username')} name="username" maxLength={30} required />
        <button type="submit" className="chip-button self-start">
          {t('admin.find')}
        </button>
      </form>
      {bannedName && <Alert tone="success">{t('admin.banned', { username: bannedName })}</Alert>}
      {message && <Alert tone="error">{message}</Alert>}
      {account.data && !account.isError && (
        <AccountDetails
          key={account.data.username}
          account={account.data}
          onBanned={handleBanned}
        />
      )}
    </section>
  );
}
