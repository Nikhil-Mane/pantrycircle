import { useQuery } from '@tanstack/react-query';

import { chatKeys, fetchConversations } from './api';
import { useChatRefreshInterval } from './connectionContext';

export function useConversations(enabled = true) {
  const refetchInterval = useChatRefreshInterval();
  return useQuery({
    queryKey: chatKeys.list,
    queryFn: ({ signal }) => fetchConversations(signal),
    enabled,
    refetchInterval,
  });
}
