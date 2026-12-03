"use client";

// Small hook for loading data from the API with loading and error states.
//
//   const { data, loading, error, reload } = useApi(() => servicesApi.list({ page }), [page]);
//
// It fetches again whenever something in `deps` changes (deps should be simple
// values like numbers and strings).

import { useCallback, useEffect, useRef, useState } from "react";

type State<T> = { data: T | null; error: string | null; key: string | null };

export function useApi<T>(fetcher: () => Promise<T>, deps: unknown[]) {
  const [state, setState] = useState<State<T>>({ data: null, error: null, key: null });
  const [reloadCount, setReloadCount] = useState(0);

  // A text "key" for the current request. When deps or reloadCount change, the key changes.
  const key = JSON.stringify([...deps, reloadCount]);

  // Always call the latest fetcher function
  const fetcherRef = useRef(fetcher);
  useEffect(() => {
    fetcherRef.current = fetcher;
  });

  useEffect(() => {
    let cancelled = false; // ignore old responses if the user changed filters quickly
    fetcherRef
      .current()
      .then((data) => {
        if (!cancelled) setState({ data, error: null, key });
      })
      .catch((err: Error) => {
        if (!cancelled) setState((old) => ({ data: old.data, error: err.message, key }));
      });
    return () => {
      cancelled = true;
    };
  }, [key]);

  // Still loading if the last finished request is not the current one
  const loading = state.key !== key;

  const reload = useCallback(() => setReloadCount((n) => n + 1), []);
  const setData = useCallback((data: T) => setState((old) => ({ ...old, data })), []);

  return { data: state.data, error: loading ? null : state.error, loading, reload, setData };
}
