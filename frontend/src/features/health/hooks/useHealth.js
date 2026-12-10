import { useContext } from "react";
import { HealthContext } from "../HealthProvider";

/** Backend health shared by the whole app: { live, ready, state, error, refetch }. */
export function useHealth() {
  const context = useContext(HealthContext);
  if (!context) throw new Error("useHealth must be used inside <HealthProvider>.");
  return context;
}
