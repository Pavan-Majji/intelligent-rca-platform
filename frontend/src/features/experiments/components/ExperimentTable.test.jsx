import { fireEvent, render, screen } from "@testing-library/react";
import { describe, expect, it, vi } from "vitest";
import { ExperimentTable } from "./ExperimentTable";

const experiment = {
  run_id: "R0001",
  fault_type: "network_delay",
  target_service: "cart",
  duration_seconds: 120,
  status: "queued",
  created_at: "2026-12-10T10:00:00Z",
};

describe("ExperimentTable", () => {
  it("renders a row and reports clicks", () => {
    const onSelect = vi.fn();
    render(<ExperimentTable experiments={[experiment]} onSelect={onSelect} />);
    expect(screen.getByText("Network delay")).toBeInTheDocument();
    expect(screen.getByText("2 min")).toBeInTheDocument();
    fireEvent.click(screen.getByText("R0001"));
    expect(onSelect).toHaveBeenCalledWith(experiment);
  });

  it("shows an empty message", () => {
    render(<ExperimentTable experiments={[]} />);
    expect(screen.getByText("No experiments yet.")).toBeInTheDocument();
  });
});
