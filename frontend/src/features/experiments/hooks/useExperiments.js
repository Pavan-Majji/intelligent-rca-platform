import { useAsync } from "@/hooks";
import { experimentsApi } from "@/services/api";

/** Page of experiments for the given filters. */
export function useExperiments({ skip, limit, status, faultType }) {
  return useAsync(
    (signal) => experimentsApi.list({ skip, limit, status, fault_type: faultType }, signal),
    [skip, limit, status, faultType],
  );
}

/** One experiment by run id. */
export function useExperiment(runId) {
  return useAsync((signal) => experimentsApi.get(runId, signal), [runId]);
}
