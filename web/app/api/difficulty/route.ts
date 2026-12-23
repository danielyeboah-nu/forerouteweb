import { NextResponse } from "next/server";
import {
  defaultMockResult,
  FIXTURE_IDS,
  isFixtureId,
  isResponseFixtureId,
  resolveFixture,
} from "@/lib/difficulty/fixtures";
import { isDifficultyMockEnabled } from "@/lib/difficulty/mockEnabled";
import {
  difficultyApiBaseUrl,
  proxyDifficultyUpstream,
} from "@/lib/difficulty/proxyUpstream";
import { validateDifficultyRequest } from "@/lib/difficulty/validateRequest";
import { assertValidDifficultyResponse } from "@/lib/difficulty/validateResponse";
import { COVERAGE_THRESHOLD, MODEL_VERSION, THRESHOLDS_VERSION } from "@/lib/difficulty";

export const runtime = "nodejs";

/**
 * POST /api/difficulty
 * - DIFFICULTY_MOCK_ENABLED=true → deterministic fixtures
 * - else DIFFICULTY_API_URL set → proxy to `${url}/v1/difficulty` (foreroute-api)
 * - else → 404
 */
export async function POST(req: Request) {
  const mockOn = isDifficultyMockEnabled();
  const upstreamBase = difficultyApiBaseUrl();

  if (!mockOn && !upstreamBase) {
    return NextResponse.json({ error: "not_found", message: "Not found" }, { status: 404 });
  }

  let body: unknown;
  try {
    body = await req.json();
  } catch {
    return NextResponse.json(
      {
        error: "invalid_request",
        message: "Request body must be JSON",
      },
      { status: 400 },
    );
  }

  const validatedRequest = validateDifficultyRequest(body);
  if (!validatedRequest.ok) {
    return NextResponse.json(
      {
        error: validatedRequest.code,
        message: validatedRequest.message,
        details: validatedRequest.details,
      },
      { status: 400 },
    );
  }

  if (!mockOn && upstreamBase) {
    const proxied = await proxyDifficultyUpstream(validatedRequest.value, {
      baseUrl: upstreamBase,
    });
    return NextResponse.json(assertValidDifficultyResponse(proxied.response));
  }

  const { fixture_id: fixtureId } = validatedRequest.value;

  try {
    // CI-only: exercise the catch path with a schema-valid DifficultyErrorCode.
    if (fixtureId === "force-throw") {
      throw new Error("Forced mock failure");
    }

    if (fixtureId && !isFixtureId(fixtureId)) {
      return NextResponse.json(
        {
          error: "unknown_fixture_id",
          message: `Unknown fixture_id: ${fixtureId}`,
          details: [...FIXTURE_IDS],
        },
        { status: 400 },
      );
    }

    if (fixtureId === "error") {
      return NextResponse.json(
        {
          error: "model_error",
          message: "Mock fixture forced an error response",
        },
        { status: 503 },
      );
    }

    if (fixtureId === "slow") {
      await new Promise((r) => setTimeout(r, 2500));
    }

    const result =
      fixtureId && isResponseFixtureId(fixtureId)
        ? resolveFixture(fixtureId)
        : defaultMockResult();

    return NextResponse.json(assertValidDifficultyResponse(result));
  } catch (err) {
    console.error("[difficulty mock]", err);
    return NextResponse.json(
      { error: "model_error", message: "Internal mock error" },
      { status: 500 },
    );
  }
}

export async function GET() {
  if (!isDifficultyMockEnabled()) {
    return NextResponse.json({ error: "not_found", message: "Not found" }, { status: 404 });
  }

  return NextResponse.json({
    service: "foreroute-difficulty-mock",
    thresholds_version: THRESHOLDS_VERSION,
    model_version: MODEL_VERSION,
    coverage_threshold: COVERAGE_THRESHOLD,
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
