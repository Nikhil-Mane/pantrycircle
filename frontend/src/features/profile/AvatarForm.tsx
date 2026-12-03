import { useMutation } from '@tanstack/react-query';
import { useTranslation } from 'react-i18next';

import { Alert } from '../../components/form/Alert';
import { TextField } from '../../components/form/Field';
import { useApiErrors } from '../../lib/useApiErrors';
import type { OwnProfile } from '../auth/types';
import { useSetCurrentUser } from '../auth/useCurrentUser';
import { uploadAvatar } from './api';
import { Avatar } from './Avatar';

const MAX_AVATAR_BYTES = 5 * 1024 * 1024;

export function AvatarForm({ user }: { user: OwnProfile }) {
  const { t } = useTranslation();
  const setCurrentUser = useSetCurrentUser();
  const upload = useMutation({ mutationFn: uploadAvatar, onSuccess: setCurrentUser });
  const { formError } = useApiErrors(upload.error);
  const isTooLarge = (upload.variables?.size ?? 0) > MAX_AVATAR_BYTES;

  return (
    <div className="form items-center text-center">
      <Avatar profile={user} />
      {formError && (
        <Alert tone="error">{isTooLarge ? t('errors.payload_too_large') : formError}</Alert>
      )}
      {upload.isSuccess && (
        <Alert tone="success">
          {upload.data.held_for_review ? t('moderation.profileHeld') : t('common.saved')}
        </Alert>
      )}
      <TextField
        label={t('profile.picture')}
        hint={t('profile.pictureHint')}
        type="file"
        accept="image/jpeg,image/png,image/webp"
        disabled={upload.isPending}
        onChange={(event) => {
          const file = event.target.files?.[0];
          if (file) upload.mutate(file);
          // Allows choosing the same file again after an error.
          event.target.value = '';
        }}
      />
    </div>
  );
}
