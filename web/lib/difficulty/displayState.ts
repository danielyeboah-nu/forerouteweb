import type { DifficultyResponse, DifficultyStars } from "./contract";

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

/**
 * Maps API success or transport failure to UI display state.
 * Server `reason` stays server-only. 4xx stays a contract error (thrown).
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
    if (input.response.reason === "ok") {
      return { kind: "rated", stars: input.response.stars };
    }
    if (input.response.reason === "out_of_coverage") {
      return { kind: "notEnoughData", hint: "outsideCoverage" };
    }
    return { kind: "notEnoughData", hint: "tryAgain" };
  }

  const { failure } = input;
  if (failure.type === "http" && failure.status >= 400 && failure.status < 500) {
    throw new DifficultyContractError(failure.status, failure.body);
  }

  return { kind: "notEnoughData", hint: "tryAgain" };
}
