import { useMutation, useQueryClient } from '@tanstack/react-query';
import { useState } from 'react';
import { useTranslation } from 'react-i18next';

import { useCurrentUser } from '../auth/useCurrentUser';
import { removeContent } from './api';

/** Shown to administrators only. A second click confirms, so no pop-up is needed. */
export function RemoveContentButton({ type, id }: { type: 'comment' | 'recipe'; id: string }) {
  const { t } = useTranslation();
  const queryClient = useQueryClient();
  const { data: user } = useCurrentUser();
  const [armed, setArmed] = useState(false);
  const remove = useMutation({
    mutationFn: () => removeContent(type, id),
    onSuccess: () => queryClient.invalidateQueries(),
  });

  if (!user?.is_admin) return null;

  return (
    <button
      type="button"
      className="link-button"
      disabled={remove.isPending}
      onClick={() => (armed ? remove.mutate() : setArmed(true))}
    >
      {remove.isError
        ? t('errors.unknown_error')
        : armed
          ? t('admin.confirmRemove')
          : t(`admin.remove.${type}`)}
    </button>
  );
}
