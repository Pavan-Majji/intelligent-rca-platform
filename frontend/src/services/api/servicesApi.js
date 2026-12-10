import { apiClient } from "./client";

export const servicesApi = {
  /** GET /services?skip&limit&q -> { items, total, skip, limit } */
  list: (params, signal) => apiClient.get("/services", { params, signal }),
  /** GET /services/{name} */
  get: (name, signal) => apiClient.get(`/services/${encodeURIComponent(name)}`, { signal }),
};
