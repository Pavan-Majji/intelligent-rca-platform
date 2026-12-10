import { apiClient } from "./client";

export const experimentsApi = {
  /** GET /experiments?skip&limit&status&fault_type&target_service -> Page */
  list: (params, signal) => apiClient.get("/experiments", { params, signal }),
  /** GET /experiments/{runId} */
  get: (runId, signal) => apiClient.get(`/experiments/${encodeURIComponent(runId)}`, { signal }),
  /** POST /experiments/run  { fault_type, target_service, duration_seconds } -> queued experiment */
  run: (body, signal) => apiClient.post("/experiments/run", body, { signal }),
};
