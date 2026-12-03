import { apiRequest } from '../../lib/apiClient';

export interface Engagement {
  rating_average: number | null;
  rating_count: number;
  comment_count: number;
  my_rating: number | null;
  is_saved: boolean;
}

export interface Comment {
  id: string;
  body: string;
  created_at: string;
  status: 'approved' | 'pending';
  author_username: string;
  author_avatar_url: string | null;
}

export interface CommentPage {
  items: Comment[];
  next_cursor: string | null;
}

const base = (recipeId: string) => `/recipes/${encodeURIComponent(recipeId)}`;

export const fetchEngagement = (recipeId: string, signal: AbortSignal) =>
  apiRequest<Engagement>(`${base(recipeId)}/engagement`, { signal });

export const rateRecipe = (recipeId: string, score: number) =>
  apiRequest<Engagement>(`${base(recipeId)}/rating`, { method: 'PUT', body: { score } });

export const setSaved = (recipeId: string, saved: boolean) =>
  apiRequest<Engagement>(`${base(recipeId)}/save`, { method: saved ? 'PUT' : 'DELETE' });

export const fetchComments = (recipeId: string, cursor: string, signal: AbortSignal) =>
  apiRequest<CommentPage>(
    `${base(recipeId)}/comments${cursor ? `?cursor=${encodeURIComponent(cursor)}` : ''}`,
    { signal },
  );

export const postComment = (recipeId: string, body: string, clientRequestId: string) =>
  apiRequest<Comment>(`${base(recipeId)}/comments`, {
    method: 'POST',
    body: { body, client_request_id: clientRequestId },
  });
