import { apiRequest } from '../../lib/apiClient';
import type { Cuisine, Diet } from '../recipes/types';

export interface Preferences {
  diet: Diet;
  cuisines: Cuisine[];
  max_calories: number | null;
  min_protein_grams: number | null;
}

export const fetchPreferences = (signal: AbortSignal) =>
  apiRequest<Preferences>('/users/me/preferences', { signal });

export const savePreferences = (body: Preferences) =>
  apiRequest<Preferences>('/users/me/preferences', { method: 'PUT', body });
