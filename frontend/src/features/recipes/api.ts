import { apiRequest } from '../../lib/apiClient';
import type { RecipeDetail, RecipeInput, RecipeMedia, SearchPage } from './types';

const UPLOAD_TIMEOUT_MS = 5 * 60_000;

export function searchRecipes(params: URLSearchParams, signal: AbortSignal) {
  return apiRequest<SearchPage>(`/search/recipes?${params.toString()}`, { signal });
}

export const fetchPopularTags = (signal: AbortSignal) =>
  apiRequest<string[]>('/search/tags', { signal });

export const fetchRecipe = (id: string, signal: AbortSignal) =>
  apiRequest<RecipeDetail>(`/recipes/${encodeURIComponent(id)}`, { signal });

export const createRecipe = (input: RecipeInput, clientRequestId: string) =>
  apiRequest<RecipeDetail>('/recipes', {
    method: 'POST',
    body: { ...input, client_request_id: clientRequestId },
  });

export const updateRecipe = (id: string, input: RecipeInput, version: number) =>
  apiRequest<RecipeDetail>(`/recipes/${id}`, { method: 'PUT', body: { ...input, version } });

export const deleteRecipe = (id: string) => apiRequest(`/recipes/${id}`, { method: 'DELETE' });

export function uploadMedia(recipeId: string, file: File) {
  const body = new FormData();
  body.append('file', file);
  const kind = file.type.startsWith('video/') ? 'video' : 'image';
  return apiRequest<RecipeMedia>(`/recipes/${recipeId}/media/${kind}`, {
    method: 'POST',
    body,
    timeoutMs: UPLOAD_TIMEOUT_MS,
  });
}

export const deleteMedia = (recipeId: string, mediaId: string) =>
  apiRequest(`/recipes/${recipeId}/media/${mediaId}`, { method: 'DELETE' });

export const suggestNames = (
  kind: 'ingredients' | 'equipment',
  query: string,
  signal: AbortSignal,
) => apiRequest<string[]>(`/catalog/${kind}?q=${encodeURIComponent(query)}`, { signal });
