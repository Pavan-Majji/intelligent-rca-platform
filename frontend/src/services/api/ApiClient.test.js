import { describe, expect, it, vi } from "vitest";
import { ApiClient } from "./ApiClient";
import { ApiError } from "./ApiError";

const jsonResponse = (body, status = 200) =>
  new Response(JSON.stringify(body), { status, headers: { "Content-Type": "application/json" } });

const makeClient = (fetchImpl, options = {}) =>
  new ApiClient({ baseUrl: "/api/v1/", fetchImpl, ...options });

describe("ApiClient", () => {
  it("builds urls and skips empty query parameters", () => {
    const client = makeClient(vi.fn());
    expect(client.buildUrl("/services", { q: "cart", skip: 0, status: "", x: undefined })).toBe(
      "/api/v1/services?q=cart&skip=0",
    );
  });

  it("returns parsed JSON on success", async () => {
    const fetchImpl = vi.fn().mockResolvedValue(jsonResponse({ ok: true }));
    await expect(makeClient(fetchImpl).get("/health")).resolves.toEqual({ ok: true });
  });

  it("sends JSON bodies on POST", async () => {
    const fetchImpl = vi.fn().mockResolvedValue(jsonResponse({ run_id: "R0001" }, 202));
    await makeClient(fetchImpl).post("/experiments/run", { duration_seconds: 60 });
    const [, init] = fetchImpl.mock.calls[0];
    expect(init.method).toBe("POST");
    expect(init.headers["Content-Type"]).toBe("application/json");
    expect(init.body).toBe('{"duration_seconds":60}');
  });

  it("turns backend error bodies into ApiError", async () => {
    const body = {
      error: { code: "not_found", message: "Missing", request_id: "r1", details: null },
    };
    const fetchImpl = vi.fn().mockResolvedValue(jsonResponse(body, 404));
    const error = await makeClient(fetchImpl)
      .get("/x")
      .catch((e) => e);
    expect(error).toBeInstanceOf(ApiError);
    expect(error).toMatchObject({
      status: 404,
      code: "not_found",
      message: "Missing",
      requestId: "r1",
    });
    expect(error.isNotFound).toBe(true);
  });

  it("handles error responses without a JSON body", async () => {
    const fetchImpl = vi.fn().mockResolvedValue(new Response("Bad gateway", { status: 502 }));
    const error = await makeClient(fetchImpl)
      .get("/x")
      .catch((e) => e);
    expect(error).toMatchObject({ status: 502, code: "http_502" });
  });

  it("reports network failures", async () => {
    const fetchImpl = vi.fn().mockRejectedValue(new TypeError("Failed to fetch"));
    const error = await makeClient(fetchImpl)
      .get("/x")
      .catch((e) => e);
    expect(error).toMatchObject({ status: 0, code: "network_error" });
  });

  it("reports timeouts", async () => {
    const fetchImpl = vi.fn(
      (_url, { signal }) =>
        new Promise((_resolve, reject) =>
          signal.addEventListener("abort", () => reject(new DOMException("aborted", "AbortError"))),
        ),
    );
    const error = await makeClient(fetchImpl, { timeoutMs: 20 })
      .get("/slow")
      .catch((e) => e);
    expect(error).toMatchObject({ code: "timeout" });
  });

  it("lets caller cancellation through unchanged", async () => {
    const fetchImpl = vi.fn(
      (_url, { signal }) =>
        new Promise((_resolve, reject) =>
          signal.addEventListener("abort", () => reject(new DOMException("aborted", "AbortError"))),
        ),
    );
    const controller = new AbortController();
    const pending = makeClient(fetchImpl).get("/x", { signal: controller.signal });
    controller.abort();
    await expect(pending).rejects.toMatchObject({ name: "AbortError" });
  });
});
