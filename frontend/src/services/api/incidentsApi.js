import { apiClient } from "./client";

export const incidentsApi = {
  /** GET /incidents/{runId}/ranking?model= -> { run_id, model_name, available_models, entries } */
  ranking: (runId, model, signal) =>
    apiClient.get(`/incidents/${encodeURIComponent(runId)}/ranking`, {
      params: { model },
      signal,
    }),
};
