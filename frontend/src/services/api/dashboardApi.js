import { apiClient } from "./client";

export const dashboardApi = {
  /** GET /dashboard/summary */
  summary: (signal) => apiClient.get("/dashboard/summary", { signal }),
};
