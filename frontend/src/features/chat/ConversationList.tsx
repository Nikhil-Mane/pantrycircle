import { useTranslation } from 'react-i18next';
import { NavLink } from 'react-router';

import { Alert } from '../../components/form/Alert';
import { useApiErrors } from '../../lib/useApiErrors';
import type { Conversation } from './api';
import { useConversations } from './useConversations';

function Preview({ conversation }: { conversation: Conversation }) {
  const { t } = useTranslation();
  const message = conversation.last_message;
  if (!message) return <>{t('chat.noMessages')}</>;
  if (message.status === 'removed') return <>{t('chat.removed')}</>;
  return <>{message.from_me ? t('chat.youSaid', { text: message.body }) : message.body}</>;
}

export function ConversationList({ className }: { className: string }) {
  const { t } = useTranslation();
  const conversations = useConversations();
  const { formError } = useApiErrors(conversations.error);

  return (
    <nav
      className={`min-h-0 overflow-y-auto rounded-3xl bg-white p-2 shadow-soft ring-1 ring-line ${className}`}
      aria-label={t('chat.conversations')}
    >
      {formError && <Alert tone="error">{formError}</Alert>}
      {conversations.isPending && <p role="status">{t('common.loading')}</p>}
      {conversations.data?.length === 0 && (
        <p className="p-3 text-sm text-muted">{t('chat.noneYet')}</p>
      )}
      <ul>
        {conversations.data?.map((conversation) => (
          <li key={conversation.id}>
            <NavLink
              to={`/chat/${conversation.id}`}
              className="flex items-center gap-3 rounded-2xl p-2.5 no-underline transition hover:bg-cream [&.active]:bg-sage"
            >
              <span
                className="grid size-11 shrink-0 place-items-center overflow-hidden rounded-full bg-forest font-bold text-white"
                aria-hidden="true"
              >
                {conversation.other.avatar_url ? (
                  <img
                    src={conversation.other.avatar_url}
                    alt=""
                    className="size-full object-cover"
                  />
                ) : (
                  conversation.other.first_name.charAt(0).toUpperCase()
                )}
              </span>
              <span className="flex min-w-0 flex-1 flex-col">
                <strong>{conversation.other.username}</strong>
                <span className="truncate text-sm text-muted">
                  <Preview conversation={conversation} />
                </span>
              </span>
              {conversation.unread > 0 && (
                <span
                  className="count-badge"
                  aria-label={t('chat.unread', { count: conversation.unread })}
                >
                  {conversation.unread}
                </span>
              )}
            </NavLink>
          </li>
        ))}
      </ul>
    </nav>
  );
}
