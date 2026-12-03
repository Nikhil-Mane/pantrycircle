import { useQueryClient } from '@tanstack/react-query';
import { useEffect, useRef } from 'react';

import { chatKeys, markRead } from './api';

/** Marks messages read once they are on screen in a visible tab. */
export function useMarkRead(conversationId: string, newestSeq: number) {
  const queryClient = useQueryClient();
  const marked = useRef(0);

  useEffect(() => {
    function mark() {
      if (document.visibilityState !== 'visible' || newestSeq <= marked.current) return;
      marked.current = newestSeq;
      markRead(conversationId, newestSeq)
        .then(() => queryClient.invalidateQueries({ queryKey: chatKeys.list }))
        // Tried again with the next message or when the tab is shown again.
        .catch(() => {
          marked.current = 0;
        });
    }

    mark();
    document.addEventListener('visibilitychange', mark);
    return () => document.removeEventListener('visibilitychange', mark);
  }, [conversationId, newestSeq, queryClient]);
}
