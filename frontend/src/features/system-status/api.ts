import { apiRequest } from '../../lib/apiClient';

export interface HealthResponse {
  status: 'ok';
}

export function fetchReadiness(signal: AbortSignal): Promise<HealthResponse> {
  return apiRequest<HealthResponse>('/health/ready', { signal });
}
