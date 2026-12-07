"use client";

import { useCallback, useState } from "react";
import { StarRating } from "@/components/difficulty/StarRating";
import type { DifficultyReason } from "@/lib/difficulty";

const DEMO_FIXTURES = ["stars-3.5", "out-of-coverage", "coverage-0.80", "coverage-0.79"] as const;

interface DifficultyPayload {
  stars: number | null;
  reason: DifficultyReason;
  probability: number | null;
  coverage_fraction: number;
  thresholds_version: string;
  model_version: string;
}

export default function DifficultyMockPage() {
  const [results, setResults] = useState<Record<string, DifficultyPayload | { error: string }>>(
    {}
  );
  const [busy, setBusy] = useState(false);

  const run = useCallback(async () => {
    setBusy(true);
    const next: Record<string, DifficultyPayload | { error: string }> = {};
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
        next[id] = (await res.json()) as DifficultyPayload;
      } catch (err) {
        next[id] = { error: String(err) };
      }
    }
    setResults(next);
    setBusy(false);
  }, []);

  return (
    <main className="min-h-screen bg-slate-950 text-slate-100 px-6 py-10">
      <h1 className="text-2xl font-semibold tracking-tight">Difficulty mock fixtures</h1>
      <p className="mt-2 max-w-xl text-slate-400 text-sm">
        QA helper for RM-6. Calls <code className="text-slate-200">POST /api/difficulty</code> with
        documented fixture ids (including the 0.80 / 0.79 coverage boundary). Does not change the
        live route product UI.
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
          const payload = results[id];
          return (
            <section key={id} className="rounded border border-slate-700 bg-slate-900 p-4">
              <h2 className="font-mono text-sm text-emerald-400">{id}</h2>
              {!payload ? (
                <p className="mt-3 text-slate-500 text-sm">Not fetched yet</p>
              ) : "error" in payload ? (
                <p className="mt-3 text-red-400 text-sm">{payload.error}</p>
              ) : (
                <div className="mt-3 space-y-2 text-sm">
                  <StarRating stars={payload.stars} reason={payload.reason} />
                  <pre className="overflow-x-auto rounded bg-black/40 p-3 text-xs text-slate-300">
                    {JSON.stringify(payload, null, 2)}
                  </pre>
                </div>
              )}
            </section>
          );
        })}
      </div>
    </main>
  );
}
