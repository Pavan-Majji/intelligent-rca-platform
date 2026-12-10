import { useState } from "react";
import { Link, useParams } from "react-router-dom";
import {
  Button,
  Card,
  EmptyState,
  ErrorState,
  FormField,
  Icon,
  PageHeader,
  Select,
  Spinner,
} from "@/components";
import { ROUTES, buildPath } from "@/config/routes";
import { useDocumentTitle } from "@/hooks";
import { formatDateTime, humanize } from "@/utils/format";
import { RankingTable } from "../components/RankingTable";
import { useRanking } from "../hooks/useRanking";

/** Ranked root causes of one run; lets the user switch between models. */
export default function IncidentRankingPage() {
  const { runId } = useParams();
  useDocumentTitle(`Root causes ${runId}`);
  const [model, setModel] = useState("");
  const { data, error, loading, refetch } = useRanking(runId, model || undefined);

  const back = (
    <Link to={buildPath(ROUTES.experimentDetail, { runId })}>
      <Button variant="ghost">
        <Icon name="arrowLeft" size={16} /> Experiment {runId}
      </Button>
    </Link>
  );

  return (
    <>
      <PageHeader
        title={`Root causes for ${runId}`}
        subtitle="Services ranked from most to least likely root cause."
        actions={back}
      />
      {loading && <Spinner />}
      {error?.isNotFound && (
        <Card>
          <EmptyState
            title="No ranking yet"
            message={error.message}
            action={
              <Button variant="secondary" onClick={refetch}>
                Check again
              </Button>
            }
          />
        </Card>
      )}
      {error && !error.isNotFound && <ErrorState error={error} onRetry={refetch} />}
      {data && (
        <Card
          title={`Model: ${humanize(data.model_name)}`}
          actions={
            data.available_models.length > 1 && (
              <FormField label="Model" htmlFor="ranking-model">
                <Select
                  id="ranking-model"
                  value={data.model_name}
                  options={data.available_models.map((name) => ({ value: name, label: name }))}
                  onChange={(event) => setModel(event.target.value)}
                />
              </FormField>
            )
          }
        >
          <RankingTable entries={data.entries} />
          <small>Generated {formatDateTime(data.generated_at)}</small>
        </Card>
      )}
    </>
  );
}
