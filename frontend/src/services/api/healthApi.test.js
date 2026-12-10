import { afterEach, describe, expect, it, vi } from "vitest";
import { ApiError } from "./ApiError";
import { apiClient } from "./client";
import { healthApi } from "./healthApi";

afterEach(() => vi.restoreAllMocks());

describe("healthApi.ready", () => {
  it("returns the report when the backend answers 503 with checks", async () => {
    const report = { status: "unavailable", checks: [{ name: "database", status: "down" }] };
    vi.spyOn(apiClient, "get").mockRejectedValue(
      new ApiError({ status: 503, code: "http_503", message: "x", payload: report }),
    );
    await expect(healthApi.ready()).resolves.toEqual(report);
  });

  it("rethrows other errors", async () => {
    vi.spyOn(apiClient, "get").mockRejectedValue(
      new ApiError({ status: 0, code: "network_error", message: "offline" }),
    );
    await expect(healthApi.ready()).rejects.toMatchObject({ code: "network_error" });
  });
});
