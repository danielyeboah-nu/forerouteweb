#!/usr/bin/env node
/**
 * Start Next with DIFFICULTY_MOCK_ENABLED=true, hit fixtures, validate responses,
 * check determinism, and probe bad requests for 4xx DifficultyError bodies.
 */
import { spawn } from "node:child_process";
import fs from "node:fs";
import path from "node:path";
import { fileURLToPath } from "node:url";
import Ajv from "ajv";
import addFormats from "ajv-formats";

const __dirname = path.dirname(fileURLToPath(import.meta.url));
const contractRoot = path.resolve(__dirname, "..");
const repoRoot = path.resolve(contractRoot, "../..");
const webRoot = path.join(repoRoot, "web");

const responseSchema = JSON.parse(
  fs.readFileSync(path.join(contractRoot, "schema", "response.schema.json"), "utf8")
);
const errorSchema = JSON.parse(
  fs.readFileSync(path.join(contractRoot, "schema", "error.schema.json"), "utf8")
);

const ajv = new Ajv({ allErrors: true, strict: false });
addFormats(ajv);
const validateResponse = ajv.compile(responseSchema);
const validateError = ajv.compile(errorSchema);

const PORT = process.env.DIFFICULTY_MOCK_PORT || "3456";
const BASE = `http://127.0.0.1:${PORT}`;

const FIXTURE_IDS = [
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
  "coverage-0.80",
  "coverage-0.79",
];

const baseBody = {
  departure_time: "2026-12-18T10:00:00-05:00",
  segments: [
    {
      polyline: [
        [-71.0589, 42.3601],
        [-71.05, 42.37],
      ],
      distance_m: 1500,
    },
  ],
};

function sleep(ms) {
  return new Promise((r) => setTimeout(r, ms));
}

async function waitForServer(url, attempts = 60) {
  for (let i = 0; i < attempts; i++) {
    try {
      const res = await fetch(url);
      if (res.ok || res.status === 404) return;
    } catch {
      // not up yet
    }
    await sleep(500);
  }
  throw new Error(`Server did not become ready at ${url}`);
}

async function post(body) {
  const res = await fetch(`${BASE}/api/difficulty`, {
    method: "POST",
    headers: { "content-type": "application/json" },
    body: JSON.stringify(body),
  });
  const json = await res.json();
  return { status: res.status, json };
}

function fail(msg) {
  console.error(`FAIL: ${msg}`);
  process.exitCode = 1;
}

async function main() {
  const child = spawn(
    "npx",
    ["next", "dev", "-p", PORT, "-H", "127.0.0.1"],
    {
      cwd: webRoot,
      env: {
        ...process.env,
        DIFFICULTY_MOCK_ENABLED: "true",
        NEXT_TELEMETRY_DISABLED: "1",
      },
      stdio: ["ignore", "pipe", "pipe"],
      detached: true,
    }
  );

  let logs = "";
  child.stdout.on("data", (d) => {
    logs += d.toString();
  });
  child.stderr.on("data", (d) => {
    logs += d.toString();
  });

  const shutdown = () => {
    if (child.pid) {
      try {
        process.kill(-child.pid, "SIGTERM");
      } catch {
        try {
          child.kill("SIGTERM");
        } catch {
          // already gone
        }
      }
    }
  };
  process.on("exit", shutdown);
  process.on("SIGINT", () => {
    shutdown();
    process.exit(1);
  });

  try {
    await waitForServer(`${BASE}/api/difficulty`);

    for (const id of FIXTURE_IDS) {
      const first = await post({ ...baseBody, fixture_id: id });
      const second = await post({ ...baseBody, fixture_id: id });
      if (first.status !== 200) {
        fail(`fixture ${id}: expected 200, got ${first.status} ${JSON.stringify(first.json)}`);
        continue;
      }
      if (!validateResponse(first.json)) {
        fail(`fixture ${id}: response schema failed ${JSON.stringify(validateResponse.errors)}`);
      }
      if (JSON.stringify(first.json) !== JSON.stringify(second.json)) {
        fail(`fixture ${id}: non-deterministic responses`);
      } else {
        console.log(`  ok fixture ${id}`);
      }
    }

    // error fixture → 503 model_error (schema-valid DifficultyError)
    {
      const res = await post({ ...baseBody, fixture_id: "error" });
      if (res.status !== 503) fail(`error fixture: expected 503, got ${res.status}`);
      if (!validateError(res.json) || res.json.error !== "model_error") {
        fail(`error fixture: expected model_error body, got ${JSON.stringify(res.json)}`);
      } else {
        console.log("  ok fixture error → 503 model_error");
      }
    }

    const badRequests = [
      { label: "now", body: { ...baseBody, departure_time: "now" } },
      { label: "tomorrow", body: { ...baseBody, departure_time: "tomorrow" } },
      {
        label: "no-offset",
        body: { ...baseBody, departure_time: "2026-12-18T10:00:00" },
      },
      { label: "source-google", body: { ...baseBody, source: "google" } },
      { label: "extra-field", body: { ...baseBody, unexpected: true } },
      {
        label: "string-polyline",
        body: {
          ...baseBody,
          segments: [{ polyline: "encoded", distance_m: 100 }],
        },
      },
      {
        label: "empty-start-end",
        body: {
          ...baseBody,
          segments: [{ start: {}, end: {}, distance_m: 100 }],
        },
      },
    ];

    for (const probe of badRequests) {
      const res = await post(probe.body);
      if (res.status < 400 || res.status >= 500) {
        fail(`bad ${probe.label}: expected 4xx, got ${res.status}`);
        continue;
      }
      if (!validateError(res.json)) {
        fail(`bad ${probe.label}: error schema failed ${JSON.stringify(validateError.errors)}`);
      } else {
        console.log(`  ok reject ${probe.label} → ${res.status} ${res.json.error}`);
      }
    }

    if (process.exitCode) {
      console.error("\nMock difficulty check failed");
      console.error(logs.slice(-2000));
      shutdown();
      await sleep(500);
      process.exit(1);
    }
    console.log("\nMock difficulty check passed");
    shutdown();
    await sleep(500);
    process.exit(0);
  } finally {
    shutdown();
  }
}

main().catch((err) => {
  console.error(err);
  process.exit(1);
});
