import { Badge, DataTable } from "@/components";
import { humanize } from "@/utils/format";

/** @param {{ services: any[] }} props */
export function ServiceTable({ services }) {
  const columns = [
    { key: "name", header: "Service", render: (row) => <strong>{row.name}</strong> },
    { key: "kind", header: "Kind", render: (row) => <Badge>{humanize(row.kind)}</Badge> },
    { key: "language", header: "Language", render: (row) => row.language ?? "-" },
    { key: "description", header: "Description", render: (row) => row.description ?? "-" },
    {
      key: "calls",
      header: "Calls",
      render: (row) => (row.calls.length ? row.calls.join(", ") : "-"),
    },
  ];
  return (
    <DataTable columns={columns} rows={services} rowKey="name" emptyMessage="No services match." />
  );
}
