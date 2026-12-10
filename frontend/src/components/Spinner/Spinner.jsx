import styles from "./Spinner.module.css";

/** Loading indicator. `label` is read by screen readers. */
export function Spinner({ size = 24, label = "Loading" }) {
  return (
    <span
      className={styles.spinner}
      style={{ width: size, height: size }}
      role="status"
      aria-label={label}
    />
  );
}
