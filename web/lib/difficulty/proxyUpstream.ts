import type { DifficultyResponse } from "./contract";
import { assertValidDifficultyResponse } from "./validateResponse";

const DEFAULT_PROXY_TIMEOUT_MS = 8_000;
/** Fallback versions when upstream is unreachable (matches mock skeleton). */
const FALLBACK_THRESHOLDS_VERSION = "stars-v1-provisional";
const FALLBACK_MODEL_VERSION = "mock-1";

export function difficultyApiBaseUrl(
  raw: string | undefined = process.env.DIFFICULTY_API_URL,
): string | null {
  if (!raw) return null;
  const trimmed = raw.trim().replace(/\/+$/, "");
  return trimmed.length > 0 ? trimmed : null;
}

export function modelUnavailableFallback(): DifficultyResponse {
  return {
    stars: null,
    reason: "model_unavailable",
    probability: null,
    coverage_fraction: 1,
    thresholds_version: FALLBACK_THRESHOLDS_VERSION,
    model_version: FALLBACK_MODEL_VERSION,
  };
}

export type ProxyUpstreamResult =
  | { ok: true; response: DifficultyResponse }
  | { ok: false; response: DifficultyResponse; cause: "timeout" | "network" | "upstream" };

/**
 * Forward a validated difficulty request body to foreroute-api
 * (`${DIFFICULTY_API_URL}/v1/difficulty`). On any failure returns an FR-9
 * `model_unavailable` body so the UI shows try-again / Not enough data.
 */
export async function proxyDifficultyUpstream(
  body: unknown,
  opts: {
    baseUrl: string;
    timeoutMs?: number;
    fetchImpl?: typeof fetch;
  },
): Promise<ProxyUpstreamResult> {
  const fetchImpl = opts.fetchImpl ?? fetch;
  const timeoutMs = opts.timeoutMs ?? DEFAULT_PROXY_TIMEOUT_MS;
  const url = `${opts.baseUrl.replace(/\/+$/, "")}/v1/difficulty`;

  let signal: AbortSignal;
  let clearTimer: (() => void) | undefined;
  try {
    // Prefer AbortSignal.timeout when available (Node 18+).
    if (typeof AbortSignal !== "undefined" && "timeout" in AbortSignal) {
      signal = AbortSignal.timeout(timeoutMs);
    } else {
      const controller = new AbortController();
      const timer = setTimeout(() => controller.abort(), timeoutMs);
      clearTimer = () => clearTimeout(timer);
      signal = controller.signal;
    }
  } catch {
    const controller = new AbortController();
    const timer = setTimeout(() => controller.abort(), timeoutMs);
    clearTimer = () => clearTimeout(timer);
    signal = controller.signal;
  }

  try {
    const res = await fetchImpl(url, {
      method: "POST",
      headers: { "Content-Type": "application/json", Accept: "application/json" },
      body: JSON.stringify(body),
      signal,
    });

    if (!res.ok) {
      return {
        ok: false,
        response: modelUnavailableFallback(),
        cause: "upstream",
      };
    }

    let json: unknown;
    try {
      json = await res.json();
    } catch {
      return {
        ok: false,
        response: modelUnavailableFallback(),
        cause: "upstream",
      };
    }

    try {
      const response = assertValidDifficultyResponse(json);
      return { ok: true, response };
    } catch {
      return {
        ok: false,
        response: modelUnavailableFallback(),
        cause: "upstream",
      };
    }
  } catch (err) {
    const name = err instanceof Error ? err.name : "";
    const cause =
      name === "TimeoutError" || name === "AbortError" ? "timeout" : "network";
    return {
      ok: false,
      response: modelUnavailableFallback(),
      cause,
    };
  } finally {
    clearTimer?.();
  }
}
