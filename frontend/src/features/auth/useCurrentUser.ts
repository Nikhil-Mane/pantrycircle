import { useQuery, useQueryClient } from '@tanstack/react-query';
import { useCallback } from 'react';

import { fetchCurrentUser } from './api';
import type { OwnProfile } from './types';

const CURRENT_USER_KEY = ['current-user'];

export function useCurrentUser() {
  return useQuery({
    queryKey: CURRENT_USER_KEY,
    queryFn: ({ signal }) => fetchCurrentUser(signal),
    staleTime: 60_000,
  });
}

/** Updates the cached user. Signing out also drops other cached private data. */
export function useSetCurrentUser() {
  const queryClient = useQueryClient();

  return useCallback(
    (user: OwnProfile | null) => {
      if (!user) {
        queryClient.removeQueries({
          predicate: (query) => query.queryKey[0] !== CURRENT_USER_KEY[0],
        });
      }
      queryClient.setQueryData(CURRENT_USER_KEY, user);
    },
    [queryClient],
  );
}
