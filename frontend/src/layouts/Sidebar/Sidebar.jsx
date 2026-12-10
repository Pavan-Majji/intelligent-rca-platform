import { NavLink } from "react-router-dom";
import { Icon } from "@/components";
import { env } from "@/config/env";
import { NAV_ITEMS } from "@/config/routes";
import { HealthIndicator } from "@/features/health";
import { classNames } from "@/utils/classNames";
import styles from "./Sidebar.module.css";

/**
 * Left navigation. Entries come from config/routes.js, so adding a page
 * to the menu never requires editing this file.
 * @param {{ open: boolean, onNavigate: () => void }} props  (open/onNavigate: mobile drawer)
 */
export function Sidebar({ open, onNavigate }) {
  return (
    <aside className={classNames(styles.sidebar, open && styles.open)}>
      <div className={styles.brand}>
        <span className={styles.logo} aria-hidden="true" />
        <div>
          <strong>{env.appName}</strong>
          <small>{env.appTag}</small>
        </div>
      </div>

      <nav className={styles.nav} aria-label="Main">
        {NAV_ITEMS.map((item) => (
          <NavLink
            key={item.path}
            to={item.path}
            end={item.path === "/"}
            onClick={onNavigate}
            className={({ isActive }) => classNames(styles.link, isActive && styles.active)}
          >
            <Icon name={item.icon} />
            {item.label}
          </NavLink>
        ))}
      </nav>

      <div className={styles.footer}>
        <HealthIndicator />
      </div>
    </aside>
  );
}
