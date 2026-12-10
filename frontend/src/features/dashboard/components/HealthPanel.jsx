import { Button, Card, Icon, StatusBadge } from "@/components";
import { useHealth } from "@/features/health";
import { humanize } from "@/utils/format";
import styles from "./Dashboard.module.css";

/** Readiness of the backend and of the target-system tools (Prometheus, Jaeger). */
export function HealthPanel() {
  const { ready, state, error, refetch, refreshing } = useHealth();

  return (
    <Card
      title="System health"
      actions={
        <Button
          variant="ghost"
          size="sm"
          onClick={refetch}
          loading={refreshing}
          aria-label="Refresh health"
        >
          <Icon name="refresh" size={16} />
        </Button>
      }
    >
      {error ? (
        <p className={styles.muted}>Cannot reach the backend. {error.message}</p>
      ) : (
        <ul className={styles.checks}>
          {(ready?.checks ?? []).map((check) => (
            <li key={check.name}>
              <span>
                {humanize(check.name)}
                {!check.required && <small className={styles.muted}> (optional)</small>}
              </span>
              <span className={styles.checkRight}>
                {check.latency_ms != null && (
                  <small className={styles.muted}>{check.latency_ms} ms</small>
                )}
                <StatusBadge status={check.status} />
              </span>
            </li>
          ))}
          {!ready && <li className={styles.muted}>Checking ({state})...</li>}
        </ul>
      )}
    </Card>
  );
}
