import { useQueryClient } from '@tanstack/react-query';
import { useEffect, useState } from 'react';

import { chatKeys } from './api';

const FIRST_RETRY_MS = 1_000;
const MAX_RETRY_MS = 30_000;
const CLOSE_SIGNED_OUT = 4401;
const CLOSE_NOT_ALLOWED = 4403;

type ServerEvent =
  { type: 'ready' | 'resync' | 'ping' } | { type: 'message'; conversation_id: string };

/** Listens for "something changed" signals and refreshes the affected data. */
export function useChatSocket(username: string | null): boolean {
  const queryClient = useQueryClient();
  const [connected, setConnected] = useState(false);

  useEffect(() => {
    if (!username) return;
    let socket: WebSocket | null = null;
    let retryTimer: ReturnType<typeof setTimeout> | undefined;
    let retryDelay = FIRST_RETRY_MS;
    let stopped = false;

    const refresh = (queryKey: readonly string[]) =>
      void queryClient.invalidateQueries({ queryKey });

    function open() {
      const scheme = window.location.protocol === 'https:' ? 'wss' : 'ws';
      socket = new WebSocket(`${scheme}://${window.location.host}/api/v1/chat/ws`);

      socket.onmessage = ({ data }) => {
        const event = JSON.parse(String(data)) as ServerEvent;
        if (event.type === 'ready' || event.type === 'resync') {
          retryDelay = FIRST_RETRY_MS;
          setConnected(true);
          // Fetches everything missed while disconnected.
          refresh(chatKeys.all);
        } else if (event.type === 'message') {
          refresh(chatKeys.list);
          refresh(chatKeys.messages(event.conversation_id));
        }
      };

      socket.onclose = ({ code }) => {
        setConnected(false);
        if (stopped || code === CLOSE_NOT_ALLOWED) return;
        // The session may have ended. This also restores a remembered device.
        if (code === CLOSE_SIGNED_OUT) refresh(['current-user']);
        // A random extra delay stops all clients reconnecting at the same moment.
        retryTimer = setTimeout(open, retryDelay + Math.random() * 500);
        retryDelay = Math.min(retryDelay * 2, MAX_RETRY_MS);
      };
    }

    open();
    return () => {
      stopped = true;
      clearTimeout(retryTimer);
      socket?.close();
      setConnected(false);
    };
  }, [username, queryClient]);

  return connected;
}
