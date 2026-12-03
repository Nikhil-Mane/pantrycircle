import { useInfiniteQuery } from '@tanstack/react-query';

import { chatKeys, fetchMessages } from './api';
import { useChatRefreshInterval } from './connectionContext';

/**
 * History in pages, newest first. A refresh reloads the loaded pages from the newest
 * one, so messages that arrived while offline appear without gaps.
 */
export function useMessages(conversationId: string) {
  const refetchInterval = useChatRefreshInterval();
  const query = useInfiniteQuery({
    queryKey: chatKeys.messages(conversationId),
    queryFn: ({ pageParam, signal }) => fetchMessages(conversationId, pageParam, signal),
    initialPageParam: 0,
    getNextPageParam: (page) => (page.has_more ? page.items[0]?.seq : undefined),
    refetchInterval,
  });
  // Pages arrive newest first; the screen shows oldest first.
  const messages = [...(query.data?.pages ?? [])].reverse().flatMap((page) => page.items);

  return { ...query, messages };
}
