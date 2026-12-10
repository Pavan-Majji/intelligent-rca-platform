import styles from "./StatCard.module.css";

/** One big number with a label (dashboard summary). */
export function StatCard({ label, value, hint }) {
  return (
    <div className={styles.card}>
      <span className={styles.label}>{label}</span>
      <strong className={styles.value}>{value}</strong>
      {hint && <span className={styles.hint}>{hint}</span>}
    </div>
  );
}
