import { ApiError } from "./ApiError";
import { apiClient } from "./client";

export const healthApi = {
  /** GET /health -> { status, app, version, environment, uptime_seconds, timestamp } */
  live: (signal) => apiClient.get("/health", { signal }),

  /**
   * GET /health/ready -> { status: "ready" | "degraded" | "unavailable", checks: [...] }
   * The backend answers 503 with the same body when the database is down; that is
   * still a valid readiness report, so it is returned instead of thrown.
   */
  async ready(signal) {
    try {
      return await apiClient.get("/health/ready", { signal });
    } catch (error) {
      if (error instanceof ApiError && error.status === 503 && error.payload?.checks) {
        return error.payload;
      }
      throw error;
    }
  },
};
