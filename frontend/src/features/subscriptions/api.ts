import { apiRequest } from '../../lib/apiClient';

export interface SocialSummary {
  followers: number;
  following: number;
  is_following: boolean;
}

const base = (username: string) => `/users/${encodeURIComponent(username)}`;

export const fetchSocial = (username: string, signal: AbortSignal) =>
  apiRequest<SocialSummary>(`${base(username)}/social`, { signal });

export const setSubscribed = (username: string, subscribed: boolean) =>
  apiRequest<SocialSummary>(`${base(username)}/subscription`, {
    method: subscribed ? 'PUT' : 'DELETE',
  });
