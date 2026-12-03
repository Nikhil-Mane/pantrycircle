import { apiRequest } from '../../lib/apiClient';
import type { OwnProfile, PublicProfile } from '../auth/types';
import type { readProfileForm } from './readProfileForm';

export const fetchProfile = (username: string, signal: AbortSignal) =>
  apiRequest<PublicProfile>(`/users/${encodeURIComponent(username)}`, { signal });

export const updateProfile = (body: ReturnType<typeof readProfileForm>) =>
  apiRequest<OwnProfile>('/users/me', { method: 'PATCH', body });

export function uploadAvatar(file: File) {
  const body = new FormData();
  body.append('file', file);
  return apiRequest<OwnProfile>('/users/me/avatar', { method: 'PUT', body });
}
