import type { ReactNode } from 'react';

import { useCurrentUser } from '../auth/useCurrentUser';
import { ChatConnectionContext } from './connectionContext';
import { useChatSocket } from './useChatSocket';

/** One live connection for the whole app, open only while someone is signed in. */
export function ChatConnectionProvider({ children }: { children: ReactNode }) {
  const { data: user } = useCurrentUser();
  const connected = useChatSocket(user?.username ?? null);

  return (
    <ChatConnectionContext.Provider value={connected}>{children}</ChatConnectionContext.Provider>
  );
}
