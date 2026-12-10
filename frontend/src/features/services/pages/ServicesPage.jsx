import { useState } from "react";
import { Card, ErrorState, FormField, Input, PageHeader, Pagination, Spinner } from "@/components";
import { useDebouncedValue, useDocumentTitle } from "@/hooks";
import { ServiceTable } from "../components/ServiceTable";
import { useServices } from "../hooks/useServices";

const PAGE_SIZE = 20;

/** Searchable catalogue of the target system's services and who they call. */
export default function ServicesPage() {
  useDocumentTitle("Services");
  const [search, setSearch] = useState("");
  const [skip, setSkip] = useState(0);
  const debouncedSearch = useDebouncedValue(search, 300);
  const { data, error, loading, refetch } = useServices({
    skip,
    limit: PAGE_SIZE,
    search: debouncedSearch,
  });

  return (
    <>
      <PageHeader
        title="Services"
        subtitle="Services of the target system and their dependencies."
      />
      <Card>
        <FormField label="Search" htmlFor="service-search">
          <Input
            id="service-search"
            type="search"
            placeholder="e.g. cart"
            value={search}
            onChange={(event) => {
              setSearch(event.target.value);
              setSkip(0);
            }}
          />
        </FormField>
        {loading && <Spinner />}
        {error && <ErrorState error={error} onRetry={refetch} />}
        {data && (
          <>
            <ServiceTable services={data.items} />
            <Pagination skip={data.skip} limit={data.limit} total={data.total} onChange={setSkip} />
          </>
        )}
      </Card>
    </>
  );
}
