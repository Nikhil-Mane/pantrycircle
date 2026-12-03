import { useQuery } from '@tanstack/react-query';

import { fetchReadiness } from './api';

export function useSystemStatus() {
  return useQuery({
    queryKey: ['system-status'],
    queryFn: ({ signal }) => fetchReadiness(signal),
  });
}
