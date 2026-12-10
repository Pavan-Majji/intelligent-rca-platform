import { classNames } from "@/utils/classNames";
import styles from "./Badge.module.css";

/** @param {{ tone?: "neutral" | "info" | "success" | "warning" | "danger", children: import("react").ReactNode }} props */
export function Badge({ tone = "neutral", children }) {
  return <span className={classNames(styles.badge, styles[tone])}>{children}</span>;
}
