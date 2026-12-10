import { render, screen } from "@testing-library/react";
import { describe, expect, it } from "vitest";
import { STATUS_TONES, StatusBadge } from "./StatusBadge";

describe("StatusBadge", () => {
  it("shows a readable label", () => {
    render(<StatusBadge status="completed" />);
    expect(screen.getByText("Completed")).toBeInTheDocument();
  });

  it("covers every backend status with a tone", () => {
    [
      "queued",
      "running",
      "completed",
      "failed",
      "up",
      "down",
      "ready",
      "degraded",
      "unavailable",
    ].forEach((status) => expect(STATUS_TONES[status]).toBeDefined());
  });

  it("falls back to neutral for unknown values", () => {
    render(<StatusBadge status="mystery" />);
    expect(screen.getByText("Mystery")).toBeInTheDocument();
  });
});
