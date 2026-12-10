import { classNames } from "@/utils/classNames";
import { Spinner } from "../Spinner/Spinner";
import styles from "./Button.module.css";

/**
 * @param {{ variant?: "primary" | "secondary" | "ghost" | "danger", size?: "sm" | "md",
 *           loading?: boolean } & import("react").ButtonHTMLAttributes<HTMLButtonElement>} props
 */
export function Button({
  variant = "primary",
  size = "md",
  loading = false,
  disabled,
  className,
  children,
  type = "button",
  ...rest
}) {
  return (
    <button
      type={type}
      className={classNames(styles.button, styles[variant], styles[size], className)}
      disabled={disabled || loading}
      aria-busy={loading || undefined}
      {...rest}
    >
      {loading && <Spinner size={14} />}
      {children}
    </button>
  );
}
