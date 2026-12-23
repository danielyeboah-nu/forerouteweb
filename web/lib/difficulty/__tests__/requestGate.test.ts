import { describe, expect, it, vi } from "vitest";
import { createDifficultyRequestGate } from "../requestGate";

describe("createDifficultyRequestGate", () => {
  it("invalidates in-flight generations when switching to Example data", async () => {
    const gate = createDifficultyRequestGate();
    const first = gate.begin();
    expect(first.isCurrent()).toBe(true);

    // Simulate a slow difficulty response still pending…
    let firstApplied = false;
    const pending = new Promise<void>((resolve) => {
      setTimeout(() => {
        if (first.isCurrent()) firstApplied = true;
        resolve();
      }, 30);
    });

    // …then the user switches to Example data (cancel + apply local ratings).
    gate.cancel();
    expect(first.isCurrent()).toBe(false);
    expect(first.signal.aborted).toBe(true);

    const example = new Map([["ex-storrow", { kind: "rated" as const, stars: 4 as const }]]);
    let ratings = example;

    await pending;
    // Stale completion must not overwrite example ratings.
    if (first.isCurrent()) ratings = new Map();
    expect(firstApplied).toBe(false);
    expect(ratings.get("ex-storrow")).toEqual({ kind: "rated", stars: 4 });
  });

  it("begin() aborts the previous signal and bumps generation", () => {
    const gate = createDifficultyRequestGate();
    const a = gate.begin();
    const b = gate.begin();
    expect(a.signal.aborted).toBe(true);
    expect(a.isCurrent()).toBe(false);
    expect(b.isCurrent()).toBe(true);
    expect(b.generation).toBeGreaterThan(a.generation);
  });

  it("ignores late setState from an aborted search after a newer begin", async () => {
    const gate = createDifficultyRequestGate();
    const search = gate.begin();

    const fetchMock = vi.fn(async (_req: unknown, opts?: { signal?: AbortSignal }) => {
      await new Promise<void>((resolve, reject) => {
        const t = setTimeout(resolve, 40);
        opts?.signal?.addEventListener("abort", () => {
          clearTimeout(t);
          reject(new DOMException("Aborted", "AbortError"));
        });
      });
      return { kind: "rated" as const, stars: 3 as const };
    });

    let applied: unknown = null;
    const searchWork = (async () => {
      try {
        const state = await fetchMock("search", { signal: search.signal });
        if (search.isCurrent()) applied = state;
      } catch {
        if (search.isCurrent()) applied = { kind: "loading" };
      }
    })();

    // Newer search / example takes over before the first fetch settles.
    const next = gate.begin();
    applied = { kind: "rated", stars: 5 };
    await searchWork;

    expect(search.isCurrent()).toBe(false);
    expect(next.isCurrent()).toBe(true);
    expect(applied).toEqual({ kind: "rated", stars: 5 });
  });
});
