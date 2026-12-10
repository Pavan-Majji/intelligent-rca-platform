import { useAsync } from "@/hooks";
import { dashboardApi } from "@/services/api";

/** Numbers and recent experiments for the dashboard. */
export function useDashboardSummary() {
  return useAsync((signal) => dashboardApi.summary(signal), []);
}
