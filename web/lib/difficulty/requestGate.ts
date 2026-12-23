/**
 * Monotonic gate so stale difficulty responses never overwrite newer search
 * or Example data ratings (AbortController alone is not enough if a caller
 * forgets to abort, or if a completion races setState after cancel).
 */
export type DifficultyRequestGate = {
  /** Abort any in-flight work and start a new generation. */
  begin: () => {
    signal: AbortSignal;
    generation: number;
    isCurrent: () => boolean;
  };
  /** Abort in-flight work and invalidate the current generation. */
  cancel: () => void;
  /** Latest generation id (0 before the first begin). */
  currentGeneration: () => number;
};

export function createDifficultyRequestGate(): DifficultyRequestGate {
  let generation = 0;
  let controller: AbortController | null = null;

  function cancel() {
    controller?.abort();
    controller = null;
    generation += 1;
  }

  function begin() {
    controller?.abort();
    controller = new AbortController();
    generation += 1;
    const myGeneration = generation;
    const signal = controller.signal;
    return {
      signal,
      generation: myGeneration,
      isCurrent: () => myGeneration === generation,
    };
  }

  return {
    begin,
    cancel,
    currentGeneration: () => generation,
  };
}
