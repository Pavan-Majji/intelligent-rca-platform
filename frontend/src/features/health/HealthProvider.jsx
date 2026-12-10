import { createContext, useMemo } from "react";
import { useAsync, useInterval } from "@/hooks";
import { healthApi } from "@/services/api";

export const HealthContext = createContext(null);

const POLL_MS = 30_000;

/**
 * Polls the backend health endpoints and shares the result with the whole app
 * (sidebar indicator, dashboard panel and settings page use the same data).
 */
export function HealthProvider({ children }) {
  const { data, error, loading, refreshing, refetch } = useAsync(async (signal) => {
    const [live, ready] = await Promise.all([healthApi.live(signal), healthApi.ready(signal)]);
    return { live, ready };
  }, []);

  useInterval(refetch, POLL_MS);

  const value = useMemo(
    () => ({
      live: data?.live ?? null,
      ready: data?.ready ?? null,
      // Overall state shown in the sidebar: "checking" | "offline" | ready | degraded | unavailable
      state: error ? "offline" : loading ? "checking" : (data?.ready?.status ?? "checking"),
      error,
      loading,
      refreshing,
      refetch,
    }),
    [data, error, loading, refreshing, refetch],
  );

  return <HealthContext.Provider value={value}>{children}</HealthContext.Provider>;
}
