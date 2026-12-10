import { ApiError } from "./ApiError";

/**
 * Thin wrapper around fetch: JSON in/out, timeout, cancellation and
 * normalised errors. One instance is shared (see ./client.js).
 */
export class ApiClient {
  /**
   * @param {{ baseUrl: string, timeoutMs?: number, fetchImpl?: typeof fetch }} options
   */
  constructor({ baseUrl, timeoutMs = 10_000, fetchImpl } = {}) {
    this.baseUrl = baseUrl.replace(/\/+$/, "");
    this.timeoutMs = timeoutMs;
    this.fetchImpl = fetchImpl ?? ((...args) => fetch(...args));
  }

  /** Build "<base>/<path>?a=1&b=2", skipping empty parameters. */
  buildUrl(path, params) {
    const query = new URLSearchParams();
    Object.entries(params ?? {}).forEach(([key, value]) => {
      if (value !== undefined && value !== null && value !== "") query.set(key, String(value));
    });
    const suffix = query.toString();
    return `${this.baseUrl}${path}${suffix ? `?${suffix}` : ""}`;
  }

  /**
   * @param {string} path           e.g. "/services"
   * @param {{ method?: string, params?: object, body?: unknown, signal?: AbortSignal }} [options]
   * @returns {Promise<any>} parsed JSON body (null for 204)
   * @throws {ApiError} for HTTP errors, network failures and timeouts
   */
  async request(path, { method = "GET", params, body, signal } = {}) {
    const controller = new AbortController();
    let timedOut = false;
    const timer = setTimeout(() => {
      timedOut = true;
      controller.abort();
    }, this.timeoutMs);
    const forwardAbort = () => controller.abort();
    signal?.addEventListener("abort", forwardAbort, { once: true });

    let response;
    try {
      response = await this.fetchImpl(this.buildUrl(path, params), {
        method,
        headers: {
          Accept: "application/json",
          ...(body !== undefined && { "Content-Type": "application/json" }),
        },
        body: body !== undefined ? JSON.stringify(body) : undefined,
        signal: controller.signal,
      });
    } catch (error) {
      if (signal?.aborted) throw error; // cancelled by the caller: not an error to show
      if (timedOut) {
        throw new ApiError({
          status: 0,
          code: "timeout",
          message: "The server took too long to respond.",
        });
      }
      throw new ApiError({
        status: 0,
        code: "network_error",
        message: "Cannot reach the server. Is the backend running?",
      });
    } finally {
      clearTimeout(timer);
      signal?.removeEventListener("abort", forwardAbort);
    }

    const payload = await this.#readJson(response);
    if (!response.ok) throw ApiError.fromResponse(response.status, payload);
    return payload;
  }

  get(path, options) {
    return this.request(path, { ...options, method: "GET" });
  }

  post(path, body, options) {
    return this.request(path, { ...options, method: "POST", body });
  }

  async #readJson(response) {
    if (response.status === 204) return null;
    try {
      return await response.json();
    } catch {
      return null; // empty or non-JSON body
    }
  }
}
