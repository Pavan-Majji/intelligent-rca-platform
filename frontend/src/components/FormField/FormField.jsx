import styles from "./FormField.module.css";

/** Label + control + hint/error text. The control must use the same `htmlFor` id. */
export function FormField({ label, htmlFor, hint, error, children }) {
  return (
    <div className={styles.field}>
      <label htmlFor={htmlFor} className={styles.label}>
        {label}
      </label>
      {children}
      {error ? (
        <small className={styles.error} role="alert">
          {error}
        </small>
      ) : (
        hint && <small className={styles.hint}>{hint}</small>
      )}
    </div>
  );
}

/** Styled <input>. */
export function Input(props) {
  return <input className={styles.control} {...props} />;
}

/** Styled <select>; `options` = [{ value, label }]. */
export function Select({ options, placeholder, ...rest }) {
  return (
    <select className={styles.control} {...rest}>
      {placeholder !== undefined && <option value="">{placeholder}</option>}
      {options.map((option) => (
        <option key={option.value} value={option.value}>
          {option.label}
        </option>
      ))}
    </select>
  );
}
