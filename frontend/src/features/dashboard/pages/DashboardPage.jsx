import { Link, useNavigate } from "react-router-dom";
import { Button, Card, ErrorState, PageHeader, Spinner, StatCard } from "@/components";
import { ROUTES, buildPath } from "@/config/routes";
import { ExperimentTable } from "@/features/experiments";
import { useDocumentTitle } from "@/hooks";
import { HealthPanel } from "../components/HealthPanel";
import { StatusBreakdown } from "../components/StatusBreakdown";
import styles from "../components/Dashboard.module.css";
import { useDashboardSummary } from "../hooks/useDashboardSummary";

/** Overview: key numbers, system health and the latest experiments. */
export default function DashboardPage() {
  useDocumentTitle("Dashboard");
  const navigate = useNavigate();
  const { data, error, loading, refetch } = useDashboardSummary();

  return (
    <>
      <PageHeader
        title="Dashboard"
        subtitle="Root cause analysis of microservice failures."
        actions={
          <Link to={ROUTES.experiments.path}>
            <Button variant="secondary">All experiments</Button>
          </Link>
        }
      />
      {loading && <Spinner />}
      {error && <ErrorState error={error} onRetry={refetch} />}
      {data && (
        <div className={styles.stats}>
          <StatCard label="Services" value={data.services_total} />
          <StatCard label="Experiments" value={data.experiments_total} />
          <StatCard label="Completed" value={data.experiments_by_status.completed} />
          <StatCard label="Runs with ranking" value={data.runs_with_ranking} />
        </div>
      )}
      <div className={styles.panels}>
        <HealthPanel />
        {data && <StatusBreakdown counts={data.experiments_by_status} />}
      </div>
      {data && (
        <Card title="Recent experiments">
          <ExperimentTable
            experiments={data.recent_experiments}
            onSelect={(row) => navigate(buildPath(ROUTES.experimentDetail, { runId: row.run_id }))}
          />
        </Card>
      )}
    </>
  );
}
