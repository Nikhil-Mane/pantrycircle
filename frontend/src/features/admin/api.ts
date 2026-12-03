import { apiRequest } from '../../lib/apiClient';

export type ContentType =
  'comment' | 'recipe' | 'recipe_media' | 'bio' | 'avatar' | 'name' | 'chat';

export interface ReviewItem {
  id: string;
  content_type: ContentType;
  author_username: string;
  excerpt: string;
  reason: string;
  provider: string;
  created_at: string;
  preview_url: string | null;
  preview_kind: 'image' | 'video' | null;
  recipe_id: string | null;
}

export interface AccountWarning {
  id: string;
  reason: string;
  content_type: ContentType;
  excerpt: string;
  created_at: string;
  revoked: boolean;
}

export interface Account {
  username: string;
  status: 'pending' | 'active' | 'suspended';
  suspended_until: string | null;
  is_admin: boolean;
  active_warnings: number;
  warnings: AccountWarning[];
}

const post = <T>(path: string, body?: object) => apiRequest<T>(path, { method: 'POST', body });
const userPath = (username: string) => `/admin/users/${encodeURIComponent(username)}`;

export const fetchQueue = (signal: AbortSignal) =>
  apiRequest<{ items: ReviewItem[]; total: number }>('/admin/review', { signal });

export const decide = (itemId: string, decision: 'approve' | 'block') =>
  post(`/admin/review/${itemId}/${decision}`);

export const removeContent = (type: 'comment' | 'recipe', id: string) =>
  post(`/admin/content/${type}/${id}/remove`);

export const fetchAccount = (username: string, signal: AbortSignal) =>
  apiRequest<Account>(userPath(username), { signal });

export const revokeWarning = (warningId: string) =>
  post<Account>(`/admin/warnings/${warningId}/revoke`);

export const liftSuspension = (username: string) =>
  post<Account>(`${userPath(username)}/lift-suspension`);

export const banAccount = (username: string, confirmation: string) =>
  post(`${userPath(username)}/ban`, { confirm_username: confirmation });
