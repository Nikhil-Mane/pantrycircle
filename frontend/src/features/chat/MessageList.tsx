import { useEffect, useRef } from 'react';
import { useTranslation } from 'react-i18next';

import type { ChatMessage } from './api';

export function MessageList({ messages }: { messages: ChatMessage[] }) {
  const { t, i18n } = useTranslation();
  const list = useRef<HTMLOListElement>(null);
  const newestSeq = messages.at(-1)?.seq;
  const time = new Intl.DateTimeFormat(i18n.language, { dateStyle: 'short', timeStyle: 'short' });

  // Follows new messages, but does not jump when older ones are loaded above.
  useEffect(() => {
    list.current?.scrollTo({ top: list.current.scrollHeight });
  }, [newestSeq]);

  return (
    <ol
      className="flex min-h-0 flex-1 flex-col gap-2 overflow-y-auto p-1"
      ref={list}
      role="log"
      aria-label={t('chat.messages')}
    >
      {messages.length === 0 && <li className="text-sm text-muted">{t('chat.noMessages')}</li>}
      {messages.map((message) => (
        <li
          key={message.id}
          className={`max-w-[85%] rounded-2xl px-4 py-2 wrap-anywhere sm:max-w-[min(70%,36rem)] ${
            message.from_me
              ? 'self-end rounded-br-sm bg-forest text-white'
              : 'self-start rounded-bl-sm bg-butter'
          }`}
          data-seq={message.seq}
        >
          {/* Rendered as text, so markup typed into a message is never run. */}
          <p className={message.status === 'removed' ? 'italic opacity-80' : 'whitespace-pre-line'}>
            {message.status === 'removed' ? t('chat.removed') : message.body}
          </p>
          <p className="text-[0.7rem] opacity-80">
            <span className="sr-only">{message.from_me ? t('chat.you') : t('chat.them')}</span>
            <time dateTime={message.created_at}>{time.format(new Date(message.created_at))}</time>
            {message.status === 'held' && <span> · {t('chat.held')}</span>}
          </p>
        </li>
      ))}
    </ol>
  );
}
