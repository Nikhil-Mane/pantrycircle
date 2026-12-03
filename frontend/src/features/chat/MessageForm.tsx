import { useMutation, useQueryClient } from '@tanstack/react-query';
import { useState, type FormEvent, type KeyboardEvent } from 'react';
import { useTranslation } from 'react-i18next';

import { Alert } from '../../components/form/Alert';
import { isNotFound } from '../../lib/apiClient';
import { useApiErrors } from '../../lib/useApiErrors';
import { chatKeys, sendMessage } from './api';

export function MessageForm({ conversationId }: { conversationId: string }) {
  const { t } = useTranslation();
  const queryClient = useQueryClient();
  const [text, setText] = useState('');
  // Kept until the send succeeds, so retrying can never deliver the message twice.
  const [messageId, setMessageId] = useState(() => crypto.randomUUID());
  const send = useMutation({
    mutationFn: (body: string) => sendMessage(conversationId, body, messageId),
    onSuccess: () => {
      setText('');
      setMessageId(crypto.randomUUID());
      void queryClient.invalidateQueries({ queryKey: chatKeys.messages(conversationId) });
      void queryClient.invalidateQueries({ queryKey: chatKeys.list });
    },
    // The other account may have gone since the chat was opened; reloading shows that.
    onError: (error) => {
      if (!isNotFound(error)) return;
      void queryClient.invalidateQueries({ queryKey: chatKeys.conversation(conversationId) });
      void queryClient.invalidateQueries({ queryKey: chatKeys.list });
    },
  });
  const { formError } = useApiErrors(send.error);

  function submit() {
    if (text.trim() && !send.isPending) send.mutate(text.trim());
  }

  function handleSubmit(event: FormEvent) {
    event.preventDefault();
    submit();
  }

  function handleKeyDown(event: KeyboardEvent<HTMLTextAreaElement>) {
    // Enter sends; Shift+Enter adds a line. Ignored while an input method is composing.
    if (event.key === 'Enter' && !event.shiftKey && !event.nativeEvent.isComposing) {
      event.preventDefault();
      submit();
    }
  }

  return (
    <form className="flex flex-col gap-1.5" onSubmit={handleSubmit}>
      {formError && <Alert tone="error">{formError}</Alert>}
      <div className="flex items-end gap-2">
        <textarea
          className="input flex-1 resize-none"
          value={text}
          rows={2}
          maxLength={1000}
          aria-label={t('chat.write')}
          placeholder={t('chat.write')}
          readOnly={send.isPending}
          onChange={(event) => setText(event.target.value)}
          onKeyDown={handleKeyDown}
        />
        <button type="submit" className="button" disabled={send.isPending || !text.trim()}>
          {t('chat.send')}
        </button>
      </div>
      <p className="text-xs text-muted">{t('chat.notice')}</p>
    </form>
  );
}
