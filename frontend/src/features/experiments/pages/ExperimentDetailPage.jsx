import { Link, useParams } from "react-router-dom";
import { Button, Card, ErrorState, Icon, PageHeader, Spinner, StatusBadge } from "@/components";
import { ROUTES, buildPath } from "@/config/routes";
import { useDocumentTitle } from "@/hooks";
import { formatDateTime, formatDuration } from "@/utils/format";
import styles from "../components/Experiments.module.css";
import { faultLabel } from "../constants";
import { useExperiment } from "../hooks/useExperiments";

/** Details of one experiment and a link to its root-cause ranking. */
export default function ExperimentDetailPage() {
  const { runId } = useParams();
  useDocumentTitle(`Experiment ${runId}`);
  const { data, error, loading, refetch } = useExperiment(runId);

  return (
    <>
      <PageHeader
        title={`Experiment ${runId}`}
        actions={
          <>
            <Link to={ROUTES.experiments.path}>
              <Button variant="ghost">
                <Icon name="arrowLeft" size={16} /> All experiments
              </Button>
            </Link>
            <Link to={buildPath(ROUTES.incident, { runId })}>
              <Button>View root causes</Button>
            </Link>
          </>
        }
      />
      {loading && <Spinner />}
      {error && <ErrorState error={error} onRetry={refetch} />}
      {data && (
        <Card title="Details">
          <dl className={styles.details}>
            <dt>Status</dt>
            <dd>
              <StatusBadge status={data.status} />
            </dd>
            <dt>Fault type</dt>
            <dd>{faultLabel(data.fault_type)}</dd>
            <dt>Target service</dt>
            <dd>{data.target_service}</dd>
            <dt>Duration</dt>
            <dd>{formatDuration(data.duration_seconds)}</dd>
            <dt>Created</dt>
            <dd>{formatDateTime(data.created_at)}</dd>
            <dt>Started</dt>
            <dd>{formatDateTime(data.started_at)}</dd>
            <dt>Finished</dt>
            <dd>{formatDateTime(data.finished_at)}</dd>
          </dl>
        </Card>
      )}
    </>
  );
}
