import { useState } from "react";
import { useNavigate } from "react-router-dom";
import { Button, Card, ErrorState, Icon, PageHeader, Pagination, Spinner } from "@/components";
import { ROUTES, buildPath } from "@/config/routes";
import { useDocumentTitle } from "@/hooks";
import { ExperimentFilters } from "../components/ExperimentFilters";
import { ExperimentTable } from "../components/ExperimentTable";
import { NewExperimentForm } from "../components/NewExperimentForm";
import { useExperiments } from "../hooks/useExperiments";

const PAGE_SIZE = 10;

/** List of experiments with filters, pagination and the "new experiment" form. */
export default function ExperimentsPage() {
  useDocumentTitle("Experiments");
  const navigate = useNavigate();
  const [filters, setFilters] = useState({ status: "", faultType: "" });
  const [skip, setSkip] = useState(0);
  const [showForm, setShowForm] = useState(false);
  const { data, error, loading, refetch } = useExperiments({ skip, limit: PAGE_SIZE, ...filters });

  const openDetail = (experiment) =>
    navigate(buildPath(ROUTES.experimentDetail, { runId: experiment.run_id }));

  return (
    <>
      <PageHeader
        title="Experiments"
        subtitle="Fault-injection runs and their status."
        actions={
          <Button onClick={() => setShowForm((open) => !open)}>
            <Icon name="plus" size={16} /> New experiment
          </Button>
        }
      />

      {showForm && (
        <Card title="New experiment">
          <NewExperimentForm
            onCancel={() => setShowForm(false)}
            onCreated={(created) => {
              setShowForm(false);
              navigate(buildPath(ROUTES.experimentDetail, { runId: created.run_id }));
            }}
          />
        </Card>
      )}

      <Card>
        <ExperimentFilters
          status={filters.status}
          faultType={filters.faultType}
          onChange={(patch) => {
            setFilters((current) => ({ ...current, ...patch }));
            setSkip(0);
          }}
        />
        {loading && <Spinner />}
        {error && <ErrorState error={error} onRetry={refetch} />}
        {data && (
          <>
            <ExperimentTable experiments={data.items} onSelect={openDetail} />
            <Pagination skip={data.skip} limit={data.limit} total={data.total} onChange={setSkip} />
          </>
        )}
      </Card>
    </>
  );
}
