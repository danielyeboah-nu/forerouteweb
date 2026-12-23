import type { Route, RouteStep } from "@/lib/types";

export type { RouteStep };

/** Prefer Mapbox step ref (I-95), then name, then route via label. */
export function roadLabelFromStep(step: RouteStep | null | undefined): string | null {
  if (!step) return null;
  if (step.ref && step.ref.trim()) {
    // "I 95;US 1" → "I-95"
    const first = step.ref.split(";")[0].trim().replace(/\s+/g, "-");
    return first || null;
  }
  if (step.name && step.name.trim() && step.name.toLowerCase() !== "unnamed") {
    return step.name.trim();
  }
  return null;
}

export function roadAtDistance(
  steps: readonly RouteStep[] | undefined,
  distanceM: number,
  fallbackRouteName?: string,
): string | null {
  if (steps && steps.length > 0) {
    for (const step of steps) {
      if (distanceM <= step.endDistanceM + 1) {
        const label = roadLabelFromStep(step);
        if (label) return label;
      }
    }
    const last = roadLabelFromStep(steps[steps.length - 1]);
    if (last) return last;
  }

  if (fallbackRouteName) {
    const via = fallbackRouteName.replace(/^via\s+/i, "").trim();
    if (via) return via;
  }
  return null;
}

/** Build coarse steps from route segments when Directions steps are absent. */
export function stepsFromRouteSegments(route: Route): RouteStep[] {
  const steps: RouteStep[] = [];
  let cum = 0;
  for (const seg of route.segments) {
    cum += seg.distance;
    const name = seg.end.name?.trim() || seg.start.name?.trim() || "";
    steps.push({ endDistanceM: cum, name });
  }
  return steps;
}

/** Shared step list for timeline + crashy-stretch road matching. */
export function routeStepsFor(route: Route): RouteStep[] {
  if (route.steps && route.steps.length > 0) return route.steps;
  return stepsFromRouteSegments(route);
}
