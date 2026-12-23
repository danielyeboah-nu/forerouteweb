import { afterEach, describe, expect, it, vi } from "vitest";
import {
  difficultyApiBaseUrl,
  modelUnavailableFallback,
  proxyDifficultyUpstream,
} from "../proxyUpstream";

const validOkBody = {
  stars: 3.5,
  reason: "ok",
  probability: 0.2,
  coverage_fraction: 1,
  thresholds_version: "stars-v1-provisional",
  model_version: "live-1",
};

afterEach(() => {
  vi.unstubAllGlobals();
  vi.restoreAllMocks();
});

describe("difficultyApiBaseUrl", () => {
  it("strips trailing slashes", () => {
    expect(difficultyApiBaseUrl("http://localhost:8000/")).toBe(
      "http://localhost:8000",
    );
    expect(difficultyApiBaseUrl("http://localhost:8000///")).toBe(
      "http://localhost:8000",
    );
  });

  it("returns null when unset or blank", () => {
    expect(difficultyApiBaseUrl(undefined)).toBeNull();
    expect(difficultyApiBaseUrl("")).toBeNull();
    expect(difficultyApiBaseUrl("   ")).toBeNull();
  });
});

describe("proxyDifficultyUpstream", () => {
  it("forwards success responses from foreroute-api", async () => {
    const fetchImpl = vi.fn(async (url: string) => {
      expect(url).toBe("http://localhost:8000/v1/difficulty");
      return {
        ok: true,
        json: async () => validOkBody,
      } as Response;
    });

    const result = await proxyDifficultyUpstream(
      { departure_time: "2026-12-18T10:00:00-05:00", segments: [] },
      { baseUrl: "http://localhost:8000/", fetchImpl: fetchImpl as unknown as typeof fetch },
    );

    expect(result.ok).toBe(true);
    if (result.ok) {
      expect(result.response.stars).toBe(3.5);
      expect(result.response.reason).toBe("ok");
    }
  });

  it("passes through optional factors and crash_history when present", async () => {
    const body = {
      ...validOkBody,
      factors: ["wet pavement"],
      crash_history: {
        status: "ok",
        index_version: "ne-crash-v1",
        coverage: "full",
        uncovered_states: [],
        outside_new_england: false,
        stretches_found: 0,
        stretches: [],
      },
    };
    const fetchImpl = vi.fn(async () => {
      return {
        ok: true,
        json: async () => body,
      } as Response;
    });

    const result = await proxyDifficultyUpstream(
      {},
      { baseUrl: "http://localhost:8000", fetchImpl: fetchImpl as unknown as typeof fetch },
    );

    expect(result.ok).toBe(true);
    if (result.ok) {
      expect(result.response).toEqual(body);
    }
  });

  it("rejects malformed factors or crash_history from upstream", async () => {
    const fetchImpl = vi.fn(async () => {
      return {
        ok: true,
        json: async () => ({
          ...validOkBody,
          crash_history: { status: "unavailable", stretches: [] },
        }),
      } as Response;
    });

    const result = await proxyDifficultyUpstream(
      {},
      { baseUrl: "http://localhost:8000", fetchImpl: fetchImpl as unknown as typeof fetch },
    );

    expect(result.ok).toBe(false);
    if (!result.ok) {
      expect(result.cause).toBe("upstream");
      expect(result.response).toEqual(modelUnavailableFallback());
    }
  });

  it("falls back to model_unavailable on non-2xx upstream", async () => {
    const fetchImpl = vi.fn(async () => {
      return {
        ok: false,
        status: 503,
        json: async () => ({ error: "model_error" }),
      } as Response;
    });

    const result = await proxyDifficultyUpstream(
      {},
      { baseUrl: "http://localhost:8000", fetchImpl: fetchImpl as unknown as typeof fetch },
    );

    expect(result.ok).toBe(false);
    if (!result.ok) {
      expect(result.cause).toBe("upstream");
      expect(result.response).toEqual(modelUnavailableFallback());
    }
  });

  it("falls back to model_unavailable on timeout / unreachable", async () => {
    const fetchImpl = vi.fn(async (_url: string, init?: RequestInit) => {
      return await new Promise<Response>((_resolve, reject) => {
        const t = setTimeout(
          () => reject(new DOMException("The operation was aborted", "TimeoutError")),
          50,
        );
        init?.signal?.addEventListener("abort", () => {
          clearTimeout(t);
          reject(new DOMException("Aborted", "AbortError"));
        });
      });
    });

    const result = await proxyDifficultyUpstream(
      {},
      {
        baseUrl: "http://localhost:8000",
        timeoutMs: 20,
        fetchImpl: fetchImpl as unknown as typeof fetch,
      },
    );

    expect(result.ok).toBe(false);
    if (!result.ok) {
      expect(["timeout", "network"]).toContain(result.cause);
      expect(result.response.stars).toBeNull();
      expect(result.response.reason).toBe("model_unavailable");
    }
  });

  it("falls back to model_unavailable on network failure", async () => {
    const fetchImpl = vi.fn(async () => {
      throw new TypeError("fetch failed");
    });

    const result = await proxyDifficultyUpstream(
      {},
      { baseUrl: "http://127.0.0.1:9", fetchImpl: fetchImpl as unknown as typeof fetch },
    );

    expect(result.ok).toBe(false);
    if (!result.ok) {
      expect(result.cause).toBe("network");
      expect(result.response).toEqual(modelUnavailableFallback());
    }
  });
});
