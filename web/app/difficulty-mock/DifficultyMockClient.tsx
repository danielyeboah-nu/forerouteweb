"use client";

import { useCallback, useState } from "react";
import { StarRating } from "@/components/difficulty/StarRating";
import {
  DifficultyContractError,
  mapDifficultyToDisplayState,
  type DifficultyDisplayState,
  type DifficultyResponse,
} from "@/lib/difficulty";

const DEMO_FIXTURES = [
  "stars-3.5",
  "out-of-coverage",
  "coverage-0.80",
  "coverage-0.79",
  "model-unavailable",
  "slow",
  "error",
] as const;

type DemoRow =
  | { kind: "display"; state: DifficultyDisplayState; raw?: unknown }
  | { kind: "contractError"; message: string };

export function DifficultyMockClient() {
  const [results, setResults] = useState<Record<string, DemoRow>>({});
  const [busy, setBusy] = useState(false);

  const run = useCallback(async () => {
    setBusy(true);
    setResults(
      Object.fromEntries(
        DEMO_FIXTURES.map((id) => [id, { kind: "display" as const, state: { kind: "loading" as const } }]),
      ),
    );

    const next: Record<string, DemoRow> = {};
    for (const id of DEMO_FIXTURES) {
      try {
        const res = await fetch("/api/difficulty", {
          method: "POST",
          headers: { "content-type": "application/json" },
          body: JSON.stringify({
            departure_time: "2026-12-18T10:00:00-05:00",
            fixture_id: id,
            segments: [
              {
                polyline: [
                  [-71.0589, 42.3601],
                  [-71.05, 42.37],
                ],
                distance_m: 1500,
              },
            ],
          }),
        });
        const json = await res.json();

        if (res.ok) {
          next[id] = {
            kind: "display",
            state: mapDifficultyToDisplayState({
              status: "ok",
              response: json as DifficultyResponse,
            }),
            raw: json,
          };
          continue;
        }

        try {
          next[id] = {
            kind: "display",
            state: mapDifficultyToDisplayState({
              status: "failure",
              failure: { type: "http", status: res.status, body: json },
            }),
            raw: json,
          };
        } catch (err) {
          if (err instanceof DifficultyContractError) {
            const message =
              json && typeof json === "object" && "message" in json && typeof json.message === "string"
                ? json.message
                : err.message;
            next[id] = { kind: "contractError", message };
          } else {
            throw err;
          }
        }
      } catch (err) {
        if (err instanceof DifficultyContractError) {
          next[id] = { kind: "contractError", message: err.message };
        } else {
          next[id] = {
            kind: "display",
            state: mapDifficultyToDisplayState({
              status: "failure",
              failure: { type: "network" },
            }),
          };
        }
      }
    }
    setResults(next);
    setBusy(false);
  }, []);

  return (
    <main className="min-h-screen bg-slate-950 text-slate-100 px-6 py-10">
      <h1 className="text-2xl font-semibold tracking-tight">Difficulty mock fixtures</h1>
      <p className="mt-2 max-w-xl text-slate-400 text-sm">
        QA helper. Calls <code className="text-slate-200">POST /api/difficulty</code> with
        documented fixture ids. Fetch failures and the 503 fixture map to{" "}
        <code className="text-slate-200">notEnoughData(tryAgain)</code>. Requires{" "}
        <code className="text-slate-200">DIFFICULTY_MOCK_ENABLED=true</code>.
      </p>
      <button
        type="button"
        onClick={run}
        disabled={busy}
        className="mt-6 rounded bg-emerald-600 px-4 py-2 text-sm font-medium disabled:opacity-50"
      >
        {busy ? "Loading…" : "Fetch demo fixtures"}
      </button>
      <div className="mt-8 grid gap-4 md:grid-cols-2">
        {DEMO_FIXTURES.map((id) => {
          const row = results[id];
          return (
            <section key={id} className="rounded border border-slate-700 bg-slate-900 p-4">
              <h2 className="font-mono text-sm text-emerald-400">{id}</h2>
              {!row ? (
                <p className="mt-3 text-slate-500 text-sm">Not fetched yet</p>
              ) : row.kind === "contractError" ? (
                <p className="mt-3 text-red-400 text-sm">{row.message}</p>
              ) : (
                <div className="mt-3 space-y-2 text-sm">
                  <StarRating state={row.state} />
                  {row.raw !== undefined ? (
                    <pre className="overflow-x-auto rounded bg-black/40 p-3 text-xs text-slate-300">
                      {JSON.stringify(row.raw, null, 2)}
                    </pre>
                  ) : null}
                </div>
              )}
            </section>
          );
        })}
      </div>
    </main>
  );
}
