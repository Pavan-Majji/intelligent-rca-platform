import { Button } from "../Button/Button";
import styles from "./ErrorState.module.css";

/**
 * Shows an ApiError (or any Error) with an optional retry button.
 * @param {{ error: Error & { requestId?: string | null }, onRetry?: () => void }} props
 */
export function ErrorState({ error, onRetry }) {
  return (
    <div className={styles.error} role="alert">
      <strong>Something went wrong</strong>
      <p>{error?.message ?? "Unknown error."}</p>
      {error?.requestId && <small>Request id: {error.requestId}</small>}
      {onRetry && (
        <Button variant="secondary" size="sm" onClick={onRetry}>
          Try again
        </Button>
      )}
    </div>
  );
}
