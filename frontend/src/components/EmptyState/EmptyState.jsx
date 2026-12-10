import styles from "./EmptyState.module.css";

/** Friendly "nothing here yet" block with an optional action button. */
export function EmptyState({ title, message, action }) {
  return (
    <div className={styles.empty}>
      <strong>{title}</strong>
      {message && <p>{message}</p>}
      {action}
    </div>
  );
}
