import { env } from "@/config/env";
import { ApiClient } from "./ApiClient";

/** The one ApiClient used by every endpoint module. */
export const apiClient = new ApiClient({ baseUrl: env.apiBaseUrl });
