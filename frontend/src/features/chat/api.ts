import { apiRequest } from '../../lib/apiClient';

export interface ChatMessage {
  id: string;
  seq: number;
  from_me: boolean;
  body: string;
  status: 'visible' | 'held' | 'removed';
  created_at: string;
}

export interface Conversation {
  id: string;
  other: { username: string; first_name: string; avatar_url: string | null };
  last_message: ChatMessage | null;
  unread: number;
}

export interface MessagePage {
  items: ChatMessage[];
  has_more: boolean;
}

const base = '/chat/conversations';
const one = (id: string) => `${base}/${encodeURIComponent(id)}`;

export const fetchConversations = (signal: AbortSignal) =>
  apiRequest<Conversation[]>(base, { signal });

export const fetchConversation = (id: string, signal: AbortSignal) =>
  apiRequest<Conversation>(one(id), { signal });

export const startConversation = (username: string) =>
  apiRequest<Conversation>(base, { method: 'POST', body: { username } });

/** `before` is a message number; 0 means the newest page. */
export const fetchMessages = (id: string, before: number, signal: AbortSignal) =>
  apiRequest<MessagePage>(`${one(id)}/messages${before ? `?before=${before}` : ''}`, { signal });

export const sendMessage = (id: string, body: string, clientMessageId: string) =>
  apiRequest<ChatMessage>(`${one(id)}/messages`, {
    method: 'POST',
    body: { body, client_message_id: clientMessageId },
  });

export const markRead = (id: string, seq: number) =>
  apiRequest<Conversation>(`${one(id)}/read`, { method: 'PUT', body: { seq } });

export const chatKeys = {
  all: ['chat'] as const,
  list: ['chat', 'list'] as const,
  conversation: (id: string) => ['chat', 'conversation', id] as const,
  messages: (id: string) => ['chat', 'messages', id] as const,
};
