import { NextResponse } from "next/server";
import {
  defaultMockResult,
  FIXTURE_IDS,
  isFixtureId,
  resolveFixture,
  type FixtureId,
} from "@/lib/difficulty/fixtures";
import { assertValidDifficultyResponse } from "@/lib/difficulty/validate";
import { MODEL_VERSION, THRESHOLDS_VERSION } from "@/lib/difficulty";

export const runtime = "nodejs";

/**
 * Mock POST /api/difficulty (RM-6).
 * Deterministic per fixture_id. Does not change /api/routes or live product scoring.
 *
 * Malformed / invalid-geometry requests return 4xx with the DifficultyError schema
 * (not a reason code). See docs/difficulty-mock-fixtures.md.
 */
export async function POST(req: Request) {
  let body: unknown;
  try {
    body = await req.json();
  } catch {
    return NextResponse.json(
      {
        error: "invalid_request",
        message: "Request body must be JSON",
      },
      { status: 400 }
    );
  }

  if (!body || typeof body !== "object" || Array.isArray(body)) {
    return NextResponse.json(
      { error: "invalid_request", message: "Request body must be a JSON object" },
      { status: 400 }
    );
  }

  const payload = body as {
    fixture_id?: unknown;
    departure_time?: unknown;
    segments?: unknown;
  };

  if (typeof payload.departure_time !== "string" || payload.departure_time.length === 0) {
    return NextResponse.json(
      {
        error: "invalid_request",
        message: "departure_time is required (ISO 8601 with offset)",
      },
      { status: 400 }
    );
  }

  if (!Array.isArray(payload.segments) || payload.segments.length === 0) {
    return NextResponse.json(
      {
        error: "invalid_request",
        message: "segments must be a non-empty array",
      },
      { status: 400 }
    );
  }

  for (let i = 0; i < payload.segments.length; i++) {
    const seg = payload.segments[i] as Record<string, unknown> | null;
    if (!seg || typeof seg !== "object") {
      return NextResponse.json(
        {
          error: "invalid_geometry",
          message: `segments[${i}] is not an object`,
        },
        { status: 400 }
      );
    }
    const hasPolyline = Array.isArray(seg.polyline) && (seg.polyline as unknown[]).length >= 2;
    const hasEndpoints =
      seg.start &&
      typeof seg.start === "object" &&
      seg.end &&
      typeof seg.end === "object";
    if (!hasPolyline && !hasEndpoints) {
      return NextResponse.json(
        {
          error: "invalid_geometry",
          message: `segments[${i}] needs a WGS84 polyline or start/end`,
          details: [`segments[${i}]: polyline must have at least 2 positions, or provide start and end`],
        },
        { status: 400 }
      );
    }
  }

  const fixtureId = payload.fixture_id;

  try {
    if (fixtureId !== undefined && typeof fixtureId !== "string") {
      return NextResponse.json(
        { error: "invalid_request", message: "fixture_id must be a string when present" },
        { status: 400 }
      );
    }

    if (fixtureId && !isFixtureId(fixtureId)) {
      return NextResponse.json(
        {
          error: "unknown_fixture_id",
          message: `Unknown fixture_id: ${fixtureId}`,
          details: [...FIXTURE_IDS],
        },
        { status: 400 }
      );
    }

    if (fixtureId === "error") {
      return NextResponse.json(
        {
          error: "model_error",
          message: "Mock fixture forced an error response",
        },
        { status: 503 }
      );
    }

    if (fixtureId === "slow") {
      await new Promise((r) => setTimeout(r, 2500));
    }

    const result =
      fixtureId && isFixtureId(fixtureId)
        ? resolveFixture(fixtureId as FixtureId)
        : defaultMockResult();

    const validated = assertValidDifficultyResponse(result);
    return NextResponse.json(validated);
  } catch (err) {
    console.error("[difficulty mock]", err);
    return NextResponse.json(
      {
        error: "invalid_request",
        message: "Internal mock error",
      },
      { status: 500 }
    );
  }
}

export async function GET() {
  return NextResponse.json({
    service: "foreroute-difficulty-mock",
    thresholds_version: THRESHOLDS_VERSION,
    model_version: MODEL_VERSION,
    coverage_threshold: 0.8,
    fixtures: [...FIXTURE_IDS],
    usage: {
      method: "POST",
      path: "/api/difficulty",
      body: {
        departure_time: "2026-12-18T10:00:00-05:00",
        fixture_id: "stars-3.5",
        segments: ["..."],
      },
    },
  });
}
