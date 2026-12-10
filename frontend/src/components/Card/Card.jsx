import { classNames } from "@/utils/classNames";
import styles from "./Card.module.css";

/**
 * Surface with an optional title row.
 * @param {{ title?: string, actions?: import("react").ReactNode, className?: string,
 *           children: import("react").ReactNode }} props
 */
export function Card({ title, actions, className, children }) {
  return (
    <section className={classNames(styles.card, className)}>
      {(title || actions) && (
        <header className={styles.header}>
          {title && <h2 className={styles.title}>{title}</h2>}
          {actions && <div className={styles.actions}>{actions}</div>}
        </header>
      )}
      <div className={styles.body}>{children}</div>
    </section>
  );
}
