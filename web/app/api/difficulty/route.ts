import { NextResponse } from "next/server";
import {
  defaultMockResult,
  isFixtureId,
  resolveFixture,
  type FixtureId,
} from "@/lib/difficulty/fixtures";
import { assertValidDifficultyResponse } from "@/lib/difficulty/validate";
import { MAPPING_VERSION } from "@/lib/difficulty";

export const runtime = "nodejs";

/**
 * Mock POST /api/difficulty (RM-6).
 * Deterministic per fixture_id. Does not change /api/routes or live product scoring.
 *
 * Fixture ids: stars-1 .. stars-5 (0.5 steps), out-of-coverage, model-unavailable, slow, error.
 * See web/lib/difficulty/fixtures.ts and contracts/difficulty/README.md.
 */
export async function POST(req: Request) {
  const body = (await req.json().catch(() => ({}))) as {
    fixture_id?: string;
    segments?: unknown[];
  };

  const fixtureId = body.fixture_id;

  try {
    if (fixtureId && !isFixtureId(fixtureId)) {
      return NextResponse.json(
        {
          error: "unknown_fixture_id",
          known: [
            "stars-1",
            "stars-1.5",
            "stars-2",
            "stars-2.5",
            "stars-3",
            "stars-3.5",
            "stars-4",
            "stars-4.5",
            "stars-5",
            "out-of-coverage",
            "model-unavailable",
            "slow",
            "error",
          ],
          mapping_version: MAPPING_VERSION,
        },
        { status: 400 }
      );
    }

    if (fixtureId === "error") {
      return NextResponse.json(
        {
          error: "model_error",
          message: "Mock fixture forced an error response",
          mapping_version: MAPPING_VERSION,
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
        error: "internal_error",
        mapping_version: MAPPING_VERSION,
      },
      { status: 500 }
    );
  }
}

export async function GET() {
  return NextResponse.json({
    service: "foreroute-difficulty-mock",
    mapping_version: MAPPING_VERSION,
    fixtures: [
      "stars-1",
      "stars-1.5",
      "stars-2",
      "stars-2.5",
      "stars-3",
      "stars-3.5",
      "stars-4",
      "stars-4.5",
      "stars-5",
      "out-of-coverage",
      "model-unavailable",
      "slow",
      "error",
    ],
    usage: {
      method: "POST",
      path: "/api/difficulty",
      body: { fixture_id: "stars-3.5", segments: ["..."] },
    },
  });
}
