import { useHealth } from "../hooks/useHealth";
import styles from "./HealthIndicator.module.css";

const LABELS = {
  checking: "Checking backend...",
  offline: "Backend offline",
  ready: "Backend ready",
  degraded: "Backend degraded",
  unavailable: "Backend unavailable",
};

/** Coloured dot + text with the overall backend state. */
export function HealthIndicator() {
  const { state } = useHealth();
  return (
    <span className={styles.indicator} title={LABELS[state]}>
      <span className={`${styles.dot} ${styles[state]}`} aria-hidden="true" />
      {LABELS[state]}
    </span>
  );
}
