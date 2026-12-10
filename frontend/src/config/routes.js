/**
 * Single source of truth for URLs and sidebar entries.
 * `nav: true` routes appear in the sidebar. Pages are attached in app/AppRoutes.jsx.
 */
export const ROUTES = Object.freeze({
  dashboard: { path: "/", label: "Dashboard", icon: "dashboard", nav: true },
  experiments: { path: "/experiments", label: "Experiments", icon: "flask", nav: true },
  experimentDetail: { path: "/experiments/:runId", label: "Experiment", nav: false },
  incident: { path: "/incidents/:runId", label: "Root causes", nav: false },
  services: { path: "/services", label: "Services", icon: "server", nav: true },
  settings: { path: "/settings", label: "Settings", icon: "settings", nav: true },
});

/**
 * Fill route parameters:  buildPath(ROUTES.incident, { runId: "R0001" }) -> "/incidents/R0001"
 * @param {{ path: string }} route
 * @param {Record<string, string>} [params]
 */
export function buildPath(route, params = {}) {
  return route.path.replace(/:(\w+)/g, (_, key) => encodeURIComponent(params[key] ?? ""));
}

export const NAV_ITEMS = Object.values(ROUTES).filter((route) => route.nav);
