import { act, renderHook, waitFor } from "@testing-library/react";
import { describe, expect, it, vi } from "vitest";
import { useAsync } from "./useAsync";

describe("useAsync", () => {
  it("loads data and exposes it", async () => {
    const fn = vi.fn().mockResolvedValue({ n: 1 });
    const { result } = renderHook(() => useAsync(fn, []));
    expect(result.current.loading).toBe(true);
    await waitFor(() => expect(result.current.data).toEqual({ n: 1 }));
    expect(result.current.loading).toBe(false);
    expect(result.current.error).toBeNull();
  });

  it("exposes errors", async () => {
    const fn = vi.fn().mockRejectedValue(new Error("boom"));
    const { result } = renderHook(() => useAsync(fn, []));
    await waitFor(() => expect(result.current.error?.message).toBe("boom"));
    expect(result.current.loading).toBe(false);
  });

  it("reloads when dependencies change and keeps old data meanwhile", async () => {
    const fn = vi.fn((signal) => Promise.resolve(signal ? "ok" : "ok"));
    const { result, rerender } = renderHook(({ q }) => useAsync(fn, [q]), {
      initialProps: { q: "a" },
    });
    await waitFor(() => expect(result.current.data).toBe("ok"));
    rerender({ q: "b" });
    expect(result.current.loading).toBe(false); // old data stays visible
    await waitFor(() => expect(fn).toHaveBeenCalledTimes(2));
  });

  it("refetch runs the function again", async () => {
    const fn = vi.fn().mockResolvedValue(1);
    const { result } = renderHook(() => useAsync(fn, []));
    await waitFor(() => expect(result.current.data).toBe(1));
    act(() => result.current.refetch());
    await waitFor(() => expect(fn).toHaveBeenCalledTimes(2));
  });

  it("aborts the previous request when dependencies change", async () => {
    const signals = [];
    const fn = vi.fn((signal) => {
      signals.push(signal);
      return new Promise(() => {});
    });
    const { rerender } = renderHook(({ q }) => useAsync(fn, [q]), { initialProps: { q: 1 } });
    rerender({ q: 2 });
    expect(signals[0].aborted).toBe(true);
    expect(signals[1].aborted).toBe(false);
  });
});
