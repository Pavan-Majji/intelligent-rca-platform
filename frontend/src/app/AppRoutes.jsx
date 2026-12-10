import { lazy } from "react";
import { Route, Routes } from "react-router-dom";
import { ROUTES } from "@/config/routes";
import { MainLayout } from "@/layouts";
import NotFoundPage from "./NotFoundPage";

// Each page is loaded on demand, so the first screen downloads less code.
const DashboardPage = lazy(() => import("@/features/dashboard/pages/DashboardPage"));
const ExperimentsPage = lazy(() => import("@/features/experiments/pages/ExperimentsPage"));
const ExperimentDetailPage = lazy(
  () => import("@/features/experiments/pages/ExperimentDetailPage"),
);
const IncidentRankingPage = lazy(() => import("@/features/incidents/pages/IncidentRankingPage"));
const ServicesPage = lazy(() => import("@/features/services/pages/ServicesPage"));
const SettingsPage = lazy(() => import("@/features/settings/pages/SettingsPage"));

/** The route table: URL (from config/routes.js) -> page component. */
export function AppRoutes() {
  return (
    <Routes>
      <Route element={<MainLayout />}>
        <Route path={ROUTES.dashboard.path} element={<DashboardPage />} />
        <Route path={ROUTES.experiments.path} element={<ExperimentsPage />} />
        <Route path={ROUTES.experimentDetail.path} element={<ExperimentDetailPage />} />
        <Route path={ROUTES.incident.path} element={<IncidentRankingPage />} />
        <Route path={ROUTES.services.path} element={<ServicesPage />} />
        <Route path={ROUTES.settings.path} element={<SettingsPage />} />
        <Route path="*" element={<NotFoundPage />} />
      </Route>
    </Routes>
  );
}
