import { useMutation, useQueryClient } from '@tanstack/react-query';
import type { FormEvent } from 'react';
import { useTranslation } from 'react-i18next';

import { Alert } from '../../components/form/Alert';
import { useApiErrors } from '../../lib/useApiErrors';
import { NameAndAgeFields } from '../auth/NameAndAgeFields';
import type { OwnProfile } from '../auth/types';
import { useSetCurrentUser } from '../auth/useCurrentUser';
import { updateProfile } from './api';
import { OptionalDetailsFields } from './OptionalDetailsFields';
import { readProfileForm } from './readProfileForm';

export function DetailsForm({ user }: { user: OwnProfile }) {
  const { t } = useTranslation();
  const queryClient = useQueryClient();
  const setCurrentUser = useSetCurrentUser();
  const save = useMutation({
    mutationFn: updateProfile,
    onSuccess: (updated) => {
      setCurrentUser(updated);
      void queryClient.invalidateQueries({ queryKey: ['profile', updated.username] });
    },
  });
  const { formError, fieldError } = useApiErrors(save.error);

  function handleSubmit(event: FormEvent<HTMLFormElement>) {
    event.preventDefault();
    save.mutate(readProfileForm(new FormData(event.currentTarget)));
  }

  return (
    <form className="form" onSubmit={handleSubmit}>
      {formError && <Alert tone="error">{formError}</Alert>}
      {save.isSuccess && (
        <Alert tone="success">
          {save.data.held_for_review ? t('moderation.profileHeld') : t('common.saved')}
        </Alert>
      )}
      <NameAndAgeFields defaults={user} fieldError={fieldError} />
      <OptionalDetailsFields defaults={user} fieldError={fieldError} />
      <button type="submit" className="button" disabled={save.isPending}>
        {t('common.save')}
      </button>
    </form>
  );
}
