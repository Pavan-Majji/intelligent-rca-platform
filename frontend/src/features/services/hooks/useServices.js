import { useAsync } from "@/hooks";
import { servicesApi } from "@/services/api";

/** Page of services; `search` filters by name. */
export function useServices({ skip, limit, search }) {
  return useAsync(
    (signal) => servicesApi.list({ skip, limit, q: search }, signal),
    [skip, limit, search],
  );
}
