import { createContext, useContext } from 'react';

export const ChatConnectionContext = createContext(false);

const CONNECTED_REFRESH_MS = 30_000;
const DISCONNECTED_REFRESH_MS = 5_000;

export const useIsChatConnected = () => useContext(ChatConnectionContext);

/** Signals can be missed, so chat data is also refreshed on a timer, faster while offline. */
export const useChatRefreshInterval = () =>
  useIsChatConnected() ? CONNECTED_REFRESH_MS : DISCONNECTED_REFRESH_MS;
