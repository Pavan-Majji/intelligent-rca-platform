import { humanize } from "@/utils/format";
import { Badge } from "../Badge/Badge";

/** Status word -> badge colour. Covers experiment and health statuses. */
export const STATUS_TONES = Object.freeze({
  queued: "neutral",
  running: "info",
  completed: "success",
  failed: "danger",
  up: "success",
  ready: "success",
  degraded: "warning",
  down: "danger",
  unavailable: "danger",
});

/** @param {{ status: string }} props */
export function StatusBadge({ status }) {
  return <Badge tone={STATUS_TONES[status] ?? "neutral"}>{humanize(status)}</Badge>;
}
