/** Fault types and statuses; values must match the backend enums (app/domain/enums.py). */
export const FAULT_TYPE_OPTIONS = [
  { value: "service_crash", label: "Service crash" },
  { value: "db_cache_failure", label: "DB / cache failure" },
  { value: "network_delay", label: "Network delay" },
  { value: "api_timeout", label: "API timeout" },
  { value: "config_error", label: "Configuration error" },
  { value: "bad_deployment", label: "Bad deployment" },
];

export const STATUS_OPTIONS = [
  { value: "queued", label: "Queued" },
  { value: "running", label: "Running" },
  { value: "completed", label: "Completed" },
  { value: "failed", label: "Failed" },
];

/** Limits mirror backend/app/domain/constants.py. */
export const DURATION_LIMITS = Object.freeze({ min: 30, max: 3600, default: 300 });

export const faultLabel = (value) =>
  FAULT_TYPE_OPTIONS.find((option) => option.value === value)?.label ?? value;
