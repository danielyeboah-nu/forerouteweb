import type { DifficultyResponse, DifficultyStars } from "./contract";
import { isDifficultyStars } from "./stars";

export type NotEnoughDataHint = "outsideCoverage" | "tryAgain";

export type DifficultyDisplayState =
  | { kind: "rated"; stars: DifficultyStars }
  | { kind: "notEnoughData"; hint: NotEnoughDataHint }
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
    };

    if (response.reason === "ok") {
      if (!isDifficultyStars(response.stars)) {
        return contractFallback(
          `ok response with stars outside half-star enum: ${String(response.stars)}`,
        );
      }
      return { kind: "rated", stars: response.stars };
    }

    if (response.stars !== null) {
      return contractFallback(
        `${response.reason} response must have stars=null, got ${String(response.stars)}`,
      );
    }

    if (response.reason === "out_of_coverage") {
      return { kind: "notEnoughData", hint: "outsideCoverage" };
    }
    if (response.reason === "model_unavailable") {
      return { kind: "notEnoughData", hint: "tryAgain" };
    }
    return contractFallback(`unknown reason: ${String(response.reason)}`);
  }

  const { failure } = input;
  if (failure.type === "http" && failure.status >= 400 && failure.status < 500) {
    throw new DifficultyContractError(failure.status, failure.body);
  }

  return { kind: "notEnoughData", hint: "tryAgain" };
}
