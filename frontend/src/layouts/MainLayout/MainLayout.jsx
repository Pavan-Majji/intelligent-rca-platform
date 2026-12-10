import { Suspense, useState } from "react";
import { Outlet, useLocation } from "react-router-dom";
import { Spinner } from "@/components";
import { Sidebar } from "../Sidebar/Sidebar";
import { Topbar } from "../Topbar/Topbar";
import styles from "./MainLayout.module.css";

/** Page frame: sidebar + top bar + the active page (<Outlet />). */
export function MainLayout() {
  const [menuOpen, setMenuOpen] = useState(false);
  const location = useLocation();

  return (
    <div className={styles.shell}>
      <Sidebar open={menuOpen} onNavigate={() => setMenuOpen(false)} />
      {menuOpen && <div className={styles.backdrop} onClick={() => setMenuOpen(false)} />}
      <div className={styles.main}>
        <Topbar onMenuClick={() => setMenuOpen(true)} />
        <main className={styles.content} key={location.pathname}>
          {/* Pages are lazy-loaded; show a spinner while their code downloads. */}
          <Suspense fallback={<Spinner label="Loading page" />}>
            <Outlet />
          </Suspense>
        </main>
      </div>
    </div>
  );
}
