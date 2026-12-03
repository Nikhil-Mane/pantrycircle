import { ApiError, apiRequest } from '../../lib/apiClient';
import type { LoginResult, OwnProfile, Registration } from './types';

const isUnauthorized = (error: unknown) => error instanceof ApiError && error.status === 401;

async function readMe(signal?: AbortSignal): Promise<OwnProfile | null> {
  try {
    return await apiRequest<OwnProfile>('/auth/me', { signal });
  } catch (error) {
    if (isUnauthorized(error)) return null;
    throw error;
  }
}

/** Returns the signed-in user, restoring the session on a remembered device. */
export async function fetchCurrentUser(signal: AbortSignal): Promise<OwnProfile | null> {
  const user = await readMe(signal);
  if (user) return user;
  try {
    return await apiRequest<OwnProfile>('/auth/restore', { method: 'POST', signal });
  } catch (error) {
    if (!isUnauthorized(error)) throw error;
    // Another tab may have restored the session a moment earlier.
    return readMe(signal);
  }
}

const post = <T>(path: string, body?: object) => apiRequest<T>(path, { method: 'POST', body });

export const register = (data: Registration) => post('/auth/register', data);
/** Works only before the email is confirmed, so the new password stands in for a login. */
export function uploadSignupPicture(username: string, password: string, file: File) {
  const body = new FormData();
  body.append('username', username);
  body.append('password', password);
  body.append('file', file);
  return post('/auth/register/picture', body);
}
export const verifyEmail = (token: string) => post('/auth/verify-email', { token });
export const resendVerification = (email: string) => post('/auth/resend-verification', { email });
export const forgotPassword = (email: string) => post('/auth/forgot-password', { email });
export const resetPassword = (token: string, password: string) =>
  post('/auth/reset-password', { token, password });
export const logout = () => post('/auth/logout');

export const login = (data: { identifier: string; password: string; remember_device: boolean }) =>
  post<LoginResult>('/auth/login', data);

export const loginWithCode = (challengeId: string, code: string) =>
  post<LoginResult>('/auth/login/code', { challenge_id: challengeId, code });

export const setTwoFactor = (enabled: boolean, password: string) =>
  apiRequest<OwnProfile>('/auth/two-factor', { method: 'PUT', body: { enabled, password } });
