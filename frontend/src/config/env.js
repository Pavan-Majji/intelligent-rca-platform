/**
 * Runtime configuration read from Vite environment variables.
 * Keep every `import.meta.env` access in this file.
 */
export const env = Object.freeze({
  apiBaseUrl: (import.meta.env.VITE_API_BASE_URL || "/api/v1").replace(/\/+$/, ""),
  appName: "Intelligent RCA Platform",
  appTag: "Batch B-12",
});
