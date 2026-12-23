import { afterEach, describe, expect, it, vi } from "vitest";
import {
  clearReverseGeocodeCache,
  hasReverseGeocodeCacheEntry,
  reverseGeocodeTown,
} from "../reverseGeocodeCache";

afterEach(() => {
  clearReverseGeocodeCache();
  vi.unstubAllGlobals();
  vi.restoreAllMocks();
});

describe("reverseGeocodeTown cache policy", () => {
  it("does not cache an aborted lookup; subsequent call re-fetches", async () => {
    const fetchMock = vi.fn();
    vi.stubGlobal("fetch", fetchMock);

    const controller = new AbortController();
    fetchMock.mockImplementationOnce(
      (_url: string, init?: { signal?: AbortSignal }) =>
        new Promise((_resolve, reject) => {
          init?.signal?.addEventListener("abort", () => {
            const err = new DOMException("Aborted", "AbortError");
            reject(err);
          });
          controller.abort();
        }),
    );

    const first = await reverseGeocodeTown(-71.1, 42.3, "pk.test", {
      signal: controller.signal,
    });
    expect(first).toBeNull();
    expect(hasReverseGeocodeCacheEntry(-71.1, 42.3)).toBe(false);
    expect(fetchMock).toHaveBeenCalledTimes(1);

    fetchMock.mockResolvedValueOnce({
      ok: true,
      json: async () => ({
        features: [
          {
            text: "Somerville",
            context: [{ id: "region.1", short_code: "US-MA" }],
          },
        ],
      }),
    });

    const second = await reverseGeocodeTown(-71.1, 42.3, "pk.test");
    expect(second).toBe("Somerville, MA");
    expect(fetchMock).toHaveBeenCalledTimes(2);
    expect(hasReverseGeocodeCacheEntry(-71.1, 42.3)).toBe(true);
  });

  it("does not cache HTTP 429; subsequent call re-fetches", async () => {
    const fetchMock = vi.fn();
    vi.stubGlobal("fetch", fetchMock);

    fetchMock.mockResolvedValueOnce({ ok: false, status: 429 });
    const first = await reverseGeocodeTown(-71.2, 42.4, "pk.test");
    expect(first).toBeNull();
    expect(hasReverseGeocodeCacheEntry(-71.2, 42.4)).toBe(false);

    fetchMock.mockResolvedValueOnce({
      ok: true,
      json: async () => ({
        features: [
          {
            text: "Cambridge",
            context: [{ id: "region.1", short_code: "US-MA" }],
          },
        ],
      }),
    });
    const second = await reverseGeocodeTown(-71.2, 42.4, "pk.test");
    expect(second).toBe("Cambridge, MA");
    expect(fetchMock).toHaveBeenCalledTimes(2);
  });

  it("does not cache HTTP 503", async () => {
    const fetchMock = vi.fn().mockResolvedValue({ ok: false, status: 503 });
    vi.stubGlobal("fetch", fetchMock);
    await reverseGeocodeTown(-71.3, 42.5, "pk.test");
    expect(hasReverseGeocodeCacheEntry(-71.3, 42.5)).toBe(false);
  });

  it("caches a confirmed empty 200 response", async () => {
    const fetchMock = vi.fn().mockResolvedValue({
      ok: true,
      json: async () => ({ features: [] }),
    });
    vi.stubGlobal("fetch", fetchMock);
    const first = await reverseGeocodeTown(-71.4, 42.6, "pk.test");
    expect(first).toBeNull();
    expect(hasReverseGeocodeCacheEntry(-71.4, 42.6)).toBe(true);

    const second = await reverseGeocodeTown(-71.4, 42.6, "pk.test");
    expect(second).toBeNull();
    expect(fetchMock).toHaveBeenCalledTimes(1);
  });
});
