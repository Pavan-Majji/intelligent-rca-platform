import { useAsync } from "@/hooks";
import { incidentsApi } from "@/services/api";

/** Ranking of one run; `model` is optional (backend picks the latest model). */
export function useRanking(runId, model) {
  return useAsync((signal) => incidentsApi.ranking(runId, model, signal), [runId, model]);
}
