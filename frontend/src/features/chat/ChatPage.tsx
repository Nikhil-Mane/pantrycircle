import { useTranslation } from 'react-i18next';
import { useParams } from 'react-router';

import { ConversationList } from './ConversationList';
import { ConversationView } from './ConversationView';

export function ChatPage() {
  const { t } = useTranslation();
  const { conversationId } = useParams();

  return (
    <div className="page py-4 sm:py-6">
      <h1 className="mb-4">{t('chat.title')}</h1>
      <div className="grid h-[calc(100svh-12rem)] min-h-104 gap-5 md:grid-cols-[20rem_minmax(0,1fr)]">
        <ConversationList className={conversationId ? 'hidden md:block' : ''} />
        {conversationId ? (
          // The key resets the typed text and read position for each conversation.
          <ConversationView key={conversationId} conversationId={conversationId} />
        ) : (
          <p className="hidden min-h-0 place-items-center rounded-3xl bg-white p-8 text-muted shadow-soft ring-1 ring-line md:grid">
            {t('chat.choose')}
          </p>
        )}
      </div>
    </div>
  );
}
