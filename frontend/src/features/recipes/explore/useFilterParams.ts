import { useSearchParams } from 'react-router';

/** Filters live in the address bar, so results can be bookmarked and Back works. */
export function useFilterParams() {
  const [params, setParams] = useSearchParams();

  function update(change: (next: URLSearchParams) => void) {
    setParams(
      (current) => {
        const next = new URLSearchParams(current);
        change(next);
        return next;
      },
      { replace: true },
    );
  }

  return {
    params,
    get: (name: string) => params.get(name) ?? '',
    getAll: (name: string) => params.getAll(name),
    set: (name: string, value: string) =>
      update((next) => (value ? next.set(name, value) : next.delete(name))),
    setAll: (name: string, values: string[]) =>
      update((next) => {
        next.delete(name);
        values.forEach((value) => next.append(name, value));
      }),
    clear: () => setParams({}, { replace: true }),
  };
}

export type FilterParams = ReturnType<typeof useFilterParams>;
