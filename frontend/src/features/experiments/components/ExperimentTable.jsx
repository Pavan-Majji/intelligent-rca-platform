import { DataTable, StatusBadge } from "@/components";
import { formatDateTime, formatDuration } from "@/utils/format";
import { faultLabel } from "../constants";

/**
 * Table of experiments (used on the dashboard and the experiments page).
 * @param {{ experiments: any[], onSelect?: (experiment: any) => void }} props
 */
export function ExperimentTable({ experiments, onSelect }) {
  const columns = [
    { key: "run_id", header: "Run", render: (row) => <strong>{row.run_id}</strong> },
    { key: "fault_type", header: "Fault", render: (row) => faultLabel(row.fault_type) },
    { key: "target_service", header: "Target" },
    {
      key: "duration_seconds",
      header: "Duration",
      render: (row) => formatDuration(row.duration_seconds),
    },
    { key: "status", header: "Status", render: (row) => <StatusBadge status={row.status} /> },
    { key: "created_at", header: "Created", render: (row) => formatDateTime(row.created_at) },
  ];
  return (
    <DataTable
      columns={columns}
      rows={experiments}
      rowKey="run_id"
      onRowClick={onSelect}
      emptyMessage="No experiments yet."
    />
  );
}
