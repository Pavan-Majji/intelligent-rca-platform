import { useCallback, useEffect, useRef, useState } from "react";

/**
 * Run an async function when the component mounts and whenever `deps` change.
 * Handles loading, errors, cancellation of outdated requests and manual refetch.
 *
 *   const { data, error, loading, refetch } = useAsync(
 *     (signal) => servicesApi.list({ q }, signal),
 *     [q],
 *   );
 *
 * `loading` is true only until the first result; later reloads set `refreshing`
 * so the screen does not flash a spinner while old data is still shown.
 *
 * @template T
 * @param {(signal: AbortSignal) => Promise<T>} asyncFn
 * @param {unknown[]} [deps]
 */
export function useAsync(asyncFn, deps = []) {
  const [state, setState] = useState({ data: null, error: null, pending: true });
  const [version, setVersion] = useState(0);
  const fnRef = useRef(asyncFn);

  useEffect(() => {
    fnRef.current = asyncFn;
  });

  useEffect(() => {
    const controller = new AbortController();
    setState((previous) => ({ ...previous, pending: true }));
    fnRef
      .current(controller.signal)
      .then((data) => {
        if (!controller.signal.aborted) setState({ data, error: null, pending: false });
      })
      .catch((error) => {
        if (controller.signal.aborted || error?.name === "AbortError") return;
        setState((previous) => ({ ...previous, error, pending: false }));
      });
    return () => controller.abort();
    // `deps` is the caller's dependency list; `version` triggers refetch().
    // eslint-disable-next-line react-hooks/exhaustive-deps
  }, [version, ...deps]);

  const refetch = useCallback(() => setVersion((value) => value + 1), []);
  const hasData = state.data !== null;

  return {
    data: state.data,
    error: state.error,
    loading: state.pending && !hasData && !state.error,
    refreshing: state.pending && (hasData || Boolean(state.error)),
    refetch,
  };
}
