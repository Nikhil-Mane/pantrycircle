import { useQuery } from '@tanstack/react-query';
import { useTranslation } from 'react-i18next';
import { Link } from 'react-router';

import { Alert } from '../../components/form/Alert';
import { Unavailable } from '../../components/Unavailable';
import { isNotFound } from '../../lib/apiClient';
import { useApiErrors } from '../../lib/useApiErrors';
import { chatKeys, fetchConversation } from './api';
import { useIsChatConnected } from './connectionContext';
import { MessageForm } from './MessageForm';
import { MessageList } from './MessageList';
import { useMarkRead } from './useMarkRead';
import { useMessages } from './useMessages';

export function ConversationView({ conversationId }: { conversationId: string }) {
  const { t } = useTranslation();
  const connected = useIsChatConnected();
  const conversation = useQuery({
    queryKey: chatKeys.conversation(conversationId),
    queryFn: ({ signal }) => fetchConversation(conversationId, signal),
  });
  const history = useMessages(conversationId);
  const { formError } = useApiErrors(conversation.error ?? history.error);
  useMarkRead(conversationId, history.messages.at(-1)?.seq ?? 0);

  // Checked first, so an old name and message box are not left on screen.
  if (isNotFound(conversation.error) || isNotFound(history.error)) {
    return (
      <section
        className="grid min-h-0 place-items-center overflow-y-auto rounded-3xl bg-white p-5 shadow-soft ring-1 ring-line"
        aria-label={t('chat.conversation')}
      >
        <Unavailable title={t('unavailable.chatTitle')} text={t('unavailable.chatText')}>
          <Link to="/chat" className="button">
            {t('chat.back')}
          </Link>
        </Unavailable>
      </section>
    );
  }

  return (
    <section
      className="flex min-h-0 flex-col gap-2 rounded-3xl bg-white p-3 shadow-soft ring-1 ring-line sm:p-5"
      aria-label={t('chat.conversation')}
    >
      <header className="flex flex-wrap items-center gap-4 border-b border-line pb-2">
        <Link to="/chat" className="font-bold md:hidden">
          ‹ {t('chat.back')}
        </Link>
        {conversation.data && (
          <h2>
            <Link to={`/u/${conversation.data.other.username}`}>
              {conversation.data.other.username}
            </Link>
          </h2>
        )}
        {!connected && (
          <span className="badge" role="status">
            {t('chat.reconnecting')}
          </span>
        )}
      </header>
      {formError && <Alert tone="error">{formError}</Alert>}
      {history.isPending && <p role="status">{t('common.loading')}</p>}
      {history.hasNextPage && (
        <button
          type="button"
          className="link-button"
          disabled={history.isFetchingNextPage}
          onClick={() => history.fetchNextPage()}
        >
          {t('chat.earlier')}
        </button>
      )}
      {history.isSuccess && <MessageList messages={history.messages} />}
      {conversation.data && <MessageForm conversationId={conversationId} />}
    </section>
  );
}
