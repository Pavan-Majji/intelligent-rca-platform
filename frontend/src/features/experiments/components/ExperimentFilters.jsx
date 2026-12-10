import { FormField, Select } from "@/components";
import { FAULT_TYPE_OPTIONS, STATUS_OPTIONS } from "../constants";
import styles from "./Experiments.module.css";

/**
 * Status and fault-type filters.
 * @param {{ status: string, faultType: string, onChange: (patch: object) => void }} props
 */
export function ExperimentFilters({ status, faultType, onChange }) {
  return (
    <div className={styles.filters}>
      <FormField label="Status" htmlFor="filter-status">
        <Select
          id="filter-status"
          value={status}
          placeholder="All statuses"
          options={STATUS_OPTIONS}
          onChange={(event) => onChange({ status: event.target.value })}
        />
      </FormField>
      <FormField label="Fault type" htmlFor="filter-fault">
        <Select
          id="filter-fault"
          value={faultType}
          placeholder="All fault types"
          options={FAULT_TYPE_OPTIONS}
          onChange={(event) => onChange({ faultType: event.target.value })}
        />
      </FormField>
    </div>
  );
}
