/**
 * Error thrown by ApiClient for every failed request.
 * `code` matches the backend error codes ("not_found", "validation_error", ...)
 * plus two client-side codes: "network_error" and "timeout".
 */
export class ApiError extends Error {
  /**
   * @param {{ status: number, code: string, message: string, details?: unknown,
   *           requestId?: string | null, payload?: unknown }} info
   */
  constructor({ status, code, message, details = null, requestId = null, payload = null }) {
    super(message);
    this.name = "ApiError";
    this.status = status;
    this.code = code;
    this.details = details;
    this.requestId = requestId;
    this.payload = payload;
  }

  /** Build an ApiError from an HTTP status and the parsed JSON body (if any). */
  static fromResponse(status, payload) {
    const error = payload?.error;
    return new ApiError({
      status,
      code: error?.code ?? `http_${status}`,
      message: error?.message ?? `Request failed (HTTP ${status}).`,
      details: error?.details ?? null,
      requestId: error?.request_id ?? null,
      payload,
    });
  }

  get isNotFound() {
    return this.status === 404;
  }
}
