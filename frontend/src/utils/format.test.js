import { describe, expect, it } from "vitest";
import { formatDateTime, formatDuration, formatScore, humanize } from "./format";

describe("format helpers", () => {
  it("humanizes enum values", () => {
    expect(humanize("network_delay")).toBe("Network delay");
    expect(humanize("db-cache")).toBe("Db cache");
    expect(humanize(null)).toBe("");
  });

  it("formats durations", () => {
    expect(formatDuration(0)).toBe("0 s");
    expect(formatDuration(90)).toBe("1 min 30 s");
    expect(formatDuration(3600)).toBe("1 h");
    expect(formatDuration(-1)).toBe("-");
  });

  it("formats scores and dates defensively", () => {
    expect(formatScore(0.91234)).toBe("0.912");
    expect(formatScore(undefined)).toBe("-");
    expect(formatDateTime(null)).toBe("-");
    expect(formatDateTime("not a date")).toBe("-");
    expect(formatDateTime("2026-12-10T10:00:00Z")).not.toBe("-");
  });
});
