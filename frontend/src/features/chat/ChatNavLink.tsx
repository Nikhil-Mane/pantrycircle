import { useTranslation } from 'react-i18next';
import { NavLink } from 'react-router';

import { useConversations } from './useConversations';

export function ChatNavLink() {
  const { t } = useTranslation();
  const { data } = useConversations();
  const unread = data?.reduce((total, conversation) => total + conversation.unread, 0) ?? 0;

  return (
    <NavLink to="/chat" className="nav-link">
      {t('nav.chat')}
      {unread > 0 && (
        <span className="count-badge" aria-label={t('chat.unread', { count: unread })}>
          {unread > 99 ? '99+' : unread}
        </span>
      )}
    </NavLink>
  );
}
