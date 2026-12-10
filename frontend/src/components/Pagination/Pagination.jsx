import { Button } from "../Button/Button";
import styles from "./Pagination.module.css";

/**
 * Previous / next controls for skip+limit pagination.
 * @param {{ skip: number, limit: number, total: number, onChange: (nextSkip: number) => void }} props
 */
export function Pagination({ skip, limit, total, onChange }) {
  if (total <= limit) return null;
  const from = total === 0 ? 0 : skip + 1;
  const to = Math.min(skip + limit, total);

  return (
    <nav className={styles.pagination} aria-label="Pagination">
      <span className={styles.range}>
        {from}-{to} of {total}
      </span>
      <Button
        variant="secondary"
        size="sm"
        disabled={skip === 0}
        onClick={() => onChange(Math.max(0, skip - limit))}
      >
        Previous
      </Button>
      <Button
        variant="secondary"
        size="sm"
        disabled={skip + limit >= total}
        onClick={() => onChange(skip + limit)}
      >
        Next
      </Button>
    </nav>
  );
}
