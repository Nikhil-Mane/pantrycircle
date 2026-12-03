import { useMutation } from '@tanstack/react-query';
import { useTranslation } from 'react-i18next';
import { useNavigate } from 'react-router';

import { Alert } from '../../components/form/Alert';
import { useApiErrors } from '../../lib/useApiErrors';
import { startConversation } from './api';

/** Opens the conversation with someone, creating it the first time. */
export function MessageButton({ username }: { username: string }) {
  const { t } = useTranslation();
  const navigate = useNavigate();
  const start = useMutation({
    mutationFn: () => startConversation(username),
    onSuccess: (conversation) => navigate(`/chat/${conversation.id}`),
  });
  const { formError } = useApiErrors(start.error);

  return (
    <>
      {formError && <Alert tone="error">{formError}</Alert>}
      <button
        type="button"
        className="button"
        disabled={start.isPending}
        onClick={() => start.mutate()}
      >
        {t('chat.message')}
      </button>
    </>
  );
}
