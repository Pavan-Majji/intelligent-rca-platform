import { env } from "@/config/env";
import { useHealth } from "@/features/health";
import { StatusBadge } from "@/components";
import { formatDuration } from "@/utils/format";
import styles from "./Settings.module.css";

/** Read-only information about the connected backend. */
export function ApiInfo() {
  const { live, state } = useHealth();
  return (
    <dl className={styles.info}>
      <dt>API base URL</dt>
      <dd>
        <code>{env.apiBaseUrl}</code>
      </dd>
      <dt>Connection</dt>
      <dd>
        {state === "offline" ? (
          <StatusBadge status="down" />
        ) : (
          <StatusBadge status={state === "checking" ? "queued" : state} />
        )}
      </dd>
      <dt>Backend version</dt>
      <dd>{live?.version ?? "-"}</dd>
      <dt>Environment</dt>
      <dd>{live?.environment ?? "-"}</dd>
      <dt>Uptime</dt>
      <dd>{live ? formatDuration(Math.round(live.uptime_seconds)) : "-"}</dd>
    </dl>
  );
}
