import type {
  CrashHistory,
  DifficultyResponse,
  DifficultyStars,
} from "./contract";
import { isDifficultyStars } from "./stars";

export type NotEnoughDataHint = "outsideCoverage" | "tryAgain";

export type DifficultyDisplayState =
  | {
      kind: "rated";
      stars: DifficultyStars;
      factors?: string[];
      crash_history?: CrashHistory;
    }
  | {
      kind: "notEnoughData";
      hint: NotEnoughDataHint;
      crash_history?: CrashHistory;
    }
  | { kind: "loading" };

export class DifficultyContractError extends Error {
  readonly status: number;
  readonly body: unknown;

  constructor(status: number, body?: unknown) {
    super(`Difficulty contract error (HTTP ${status})`);
    this.name = "DifficultyContractError";
    this.status = status;
    this.body = body;
  }
}

export type DifficultyTransportFailure =
  | { type: "http"; status: number; body?: unknown }
  | { type: "network" }
  | { type: "timeout" };

function contractFallback(detail: string): DifficultyDisplayState {
  if (typeof console !== "undefined" && typeof console.error === "function") {
    console.error(`[difficulty] contract error: ${detail}`);
  }
  return { kind: "notEnoughData", hint: "tryAgain" };
}

/**
 * Maps API success or transport failure to UI display state.
 * Server `reason` stays server-only. Invalid star values are never rounded.
 * 4xx stays a contract error (thrown).
 */
export function mapDifficultyToDisplayState(
  input:
    | { status: "loading" }
    | { status: "ok"; response: DifficultyResponse }
    | { status: "failure"; failure: DifficultyTransportFailure },
): DifficultyDisplayState {
  if (input.status === "loading") {
    return { kind: "loading" };
  }

  if (input.status === "ok") {
    // Runtime wire shape may violate the TS union; validate without rounding.
    const response = input.response as {
      stars: unknown;
      reason: string;
      factors?: string[];
      crash_history?: CrashHistory;
    };
    const crash =
      response.crash_history !== undefined
        ? { crash_history: response.crash_history }
        : {};

    if (response.reason === "ok") {
      if (!isDifficultyStars(response.stars)) {
        return contractFallback(
          `ok response with stars outside half-star enum: ${String(response.stars)}`,
        );
      }
      const factors =
        Array.isArray(response.factors) && response.factors.length > 0
          ? { factors: response.factors }
          : {};
      return { kind: "rated", stars: response.stars, ...factors, ...crash };
    }

    if (response.stars !== null) {
      return contractFallback(
        `${response.reason} response must have stars=null, got ${String(response.stars)}`,
      );
    }

    if (response.reason === "out_of_coverage") {
      return { kind: "notEnoughData", hint: "outsideCoverage", ...crash };
    }
    if (response.reason === "model_unavailable") {
      return { kind: "notEnoughData", hint: "tryAgain", ...crash };
    }
    return contractFallback(`unknown reason: ${String(response.reason)}`);
  }

  const { failure } = input;
  if (failure.type === "http" && failure.status >= 400 && failure.status < 500) {
    throw new DifficultyContractError(failure.status, failure.body);
  }

  return { kind: "notEnoughData", hint: "tryAgain" };
}
