import { useMutation, useQuery, useQueryClient } from '@tanstack/react-query';

import { fetchEngagement, rateRecipe, setSaved, type Engagement } from './api';

/** Ratings and saved state of one recipe, kept apart from the recipe itself. */
export function useEngagement(recipeId: string) {
  const queryClient = useQueryClient();
  const queryKey = ['engagement', recipeId];

  const store = (engagement: Engagement) => {
    queryClient.setQueryData(queryKey, engagement);
    // Cards and sort orders in lists have changed too.
    void queryClient.invalidateQueries({ queryKey: ['recipes'] });
  };

  return {
    engagement: useQuery({
      queryKey,
      queryFn: ({ signal }) => fetchEngagement(recipeId, signal),
    }),
    rate: useMutation({
      mutationFn: (score: number) => rateRecipe(recipeId, score),
      onSuccess: store,
    }),
    save: useMutation({
      mutationFn: (saved: boolean) => setSaved(recipeId, saved),
      onSuccess: store,
    }),
  };
}
