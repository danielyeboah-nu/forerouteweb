/**
 * Runtime scoring / star-mapping entry (skeleton).
 * Live feature assembly + model call land later; until then POST /api/difficulty
 * serves deterministic fixtures only.
 */

export {
  COVERAGE_THRESHOLD,
  type CrashHistory,
  type CrashHistoryOk,
  type CrashHistoryStretch,
  type CrashHistoryUnavailable,
  type DifficultyError,
  type DifficultyReason,
  type DifficultyRequest,
  type DifficultyResponse,
  type DifficultyStars,
} from "./contract";

export {
  DifficultyContractError,
  mapDifficultyToDisplayState,
  type DifficultyDisplayState,
  type DifficultyTransportFailure,
  type NotEnoughDataHint,
} from "./displayState";

export { isDifficultyStars, displayStarsText, a11yStarsText } from "./stars";

export {
  formatDifficultyFactors,
  DIFFICULTY_FACTOR_CODES,
  type DifficultyFactorCode,
} from "./factors";

export {
  departureTimeWithOffset,
  difficultyRequestForRoute,
  fetchDifficultyDisplayState,
} from "./client";

export {
  createDifficultyRequestGate,
  type DifficultyRequestGate,
} from "./requestGate";

export {
  difficultyApiBaseUrl,
  modelUnavailableFallback,
  proxyDifficultyUpstream,
} from "./proxyUpstream";

export const THRESHOLDS_VERSION = "stars-v1-provisional";
export const MODEL_VERSION = "mock-1";
