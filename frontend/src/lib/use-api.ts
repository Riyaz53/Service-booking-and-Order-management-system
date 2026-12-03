"use client";

// Small hook for loading data from the API with loading and error states.
//
//   const { data, loading, error, reload } = useApi(() => servicesApi.list({ page }), [page]);
//
// It runs the function again whenever something in `deps` changes.

import { useCallback, useEffect, useState } from "react";

export function useApi<T>(fetcher: () => Promise<T>, deps: unknown[]) {
  const [data, setData] = useState<T | null>(null);
  const [loading, setLoading] = useState(true);
  const [error, setError] = useState<string | null>(null);
  const [reloadCount, setReloadCount] = useState(0);

  // eslint-disable-next-line react-hooks/exhaustive-deps
  const load = useCallback(fetcher, deps);

  useEffect(() => {
    let cancelled = false; // ignore old responses if the user changed filters quickly
    setLoading(true);
    setError(null);
    load()
      .then((result) => !cancelled && setData(result))
      .catch((err: Error) => !cancelled && setError(err.message))
      .finally(() => !cancelled && setLoading(false));
    return () => {
      cancelled = true;
    };
  }, [load, reloadCount]);

  const reload = useCallback(() => setReloadCount((n) => n + 1), []);

  return { data, loading, error, reload, setData };
}
