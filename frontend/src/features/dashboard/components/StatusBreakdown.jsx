import { Card } from "@/components";
import { humanize } from "@/utils/format";
import styles from "./Dashboard.module.css";

/**
 * Horizontal bars with the number of experiments per status.
 * @param {{ counts: Record<string, number> }} props
 */
export function StatusBreakdown({ counts }) {
  const entries = Object.entries(counts);
  const max = Math.max(...entries.map(([, value]) => value), 1);
  return (
    <Card title="Experiments by status">
      <ul className={styles.bars}>
        {entries.map(([status, value]) => (
          <li key={status}>
            <span>{humanize(status)}</span>
            <div className={styles.track}>
              <div className={styles.fill} style={{ width: `${(value / max) * 100}%` }} />
            </div>
            <strong>{value}</strong>
          </li>
        ))}
      </ul>
    </Card>
  );
}
