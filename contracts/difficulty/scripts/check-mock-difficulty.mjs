#!/usr/bin/env node
/**
 * Build Next once with the mock flag unset, then:
 * 1) `next start` with DIFFICULTY_MOCK_ENABLED=true — fixtures, determinism,
 *    bad-request 4xx, catch-path model_error, GET /difficulty-mock → 200
 * 2) `next start` with the flag false — page and API → 404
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

function fail(msg) {
  console.error(`FAIL: ${msg}`);
  process.exitCode = 1;
}

function run(command, args, env) {
  return new Promise((resolve, reject) => {
    const child = spawn(command, args, {
      cwd: webRoot,
      env: { ...process.env, NEXT_TELEMETRY_DISABLED: "1", ...env },
      stdio: ["ignore", "pipe", "pipe"],
    });
    let logs = "";
    child.stdout.on("data", (d) => {
      logs += d.toString();
    });
    child.stderr.on("data", (d) => {
      logs += d.toString();
    });
    child.on("error", reject);
    child.on("close", (code) => {
      if (code === 0) resolve(logs);
      else reject(new Error(`${command} ${args.join(" ")} exited ${code}\n${logs.slice(-4000)}`));
    });
  });
}

function startServer(mockEnabled) {
  const child = spawn("npx", ["next", "start", "-p", PORT, "-H", "127.0.0.1"], {
    cwd: webRoot,
    env: {
      ...process.env,
      DIFFICULTY_MOCK_ENABLED: mockEnabled ? "true" : "false",
      NEXT_TELEMETRY_DISABLED: "1",
    },
    stdio: ["ignore", "pipe", "pipe"],
    detached: true,
  });

  let logs = "";
  let exited = false;
  let exitCode = null;
  child.stdout.on("data", (d) => {
    logs += d.toString();
  });
  child.stderr.on("data", (d) => {
    logs += d.toString();
  });
  child.on("close", (code) => {
    exited = true;
    exitCode = code;
  });

  const shutdown = async () => {
    if (!child.pid || exited) return;
    try {
      process.kill(-child.pid, "SIGTERM");
    } catch {
      try {
        child.kill("SIGTERM");
      } catch {
        // already gone
      }
    }
    for (let i = 0; i < 40 && !exited; i++) {
      await sleep(250);
    }
    if (!exited) {
      try {
        process.kill(-child.pid, "SIGKILL");
      } catch {
        try {
          child.kill("SIGKILL");
        } catch {
          // already gone
        }
      }
      await sleep(500);
    }
  };

  return {
    child,
    getLogs: () => logs,
    shutdown,
    hasExited: () => exited,
    exitCode: () => exitCode,
  };
}

async function waitForPortFree(attempts = 40) {
  for (let i = 0; i < attempts; i++) {
    try {
      await fetch(`${BASE}/api/difficulty`);
      await sleep(250);
    } catch {
      return;
    }
  }
  throw new Error(`Port ${PORT} still accepting connections after shutdown`);
}

async function waitForServer(server, url, attempts = 90) {
  for (let i = 0; i < attempts; i++) {
    if (server.hasExited()) {
      throw new Error(
        `next start exited early (code ${server.exitCode()})\n${server.getLogs().slice(-4000)}`
      );
    }
    try {
      const res = await fetch(url);
      if (res.status === 200 || res.status === 404 || res.status === 405) return;
    } catch {
      // not up yet
    }
    await sleep(500);
  }
  throw new Error(`Server did not become ready at ${url}\n${server.getLogs().slice(-4000)}`);
}

async function post(body) {
  const res = await fetch(`${BASE}/api/difficulty`, {
    method: "POST",
    headers: { "content-type": "application/json" },
    body: JSON.stringify(body),
  });
  const json = await res.json().catch(() => null);
  return { status: res.status, json };
}

async function runEnabledChecks() {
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

  {
    const res = await post({ ...baseBody, fixture_id: "error" });
    if (res.status !== 503) fail(`error fixture: expected 503, got ${res.status}`);
    if (!validateError(res.json) || res.json.error !== "model_error") {
      fail(`error fixture: expected model_error body, got ${JSON.stringify(res.json)}`);
    } else {
      console.log("  ok fixture error → 503 model_error");
    }
  }

  {
    const res = await post({ ...baseBody, fixture_id: "force-throw" });
    if (res.status !== 500) fail(`force-throw: expected 500, got ${res.status}`);
    if (!validateError(res.json) || res.json.error !== "model_error") {
      fail(`force-throw: expected model_error body, got ${JSON.stringify(res.json)}`);
    } else {
      console.log("  ok catch path → 500 model_error");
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

  const page = await fetch(`${BASE}/difficulty-mock`);
  if (page.status !== 200) {
    fail(`GET /difficulty-mock with flag on: expected 200, got ${page.status}`);
  } else {
    console.log("  ok GET /difficulty-mock → 200 (runtime flag on)");
  }
}

async function runDisabledChecks() {
  const page = await fetch(`${BASE}/difficulty-mock`);
  if (page.status !== 404) {
    fail(`GET /difficulty-mock with flag off: expected 404, got ${page.status}`);
  } else {
    console.log("  ok GET /difficulty-mock → 404 (runtime flag off)");
  }

  const api = await post(baseBody);
  if (api.status !== 404) {
    fail(`POST /api/difficulty with flag off: expected 404, got ${api.status}`);
  } else {
    console.log("  ok POST /api/difficulty → 404 (runtime flag off)");
  }
}

async function main() {
  console.log("Building web with DIFFICULTY_MOCK_ENABLED unset…");
  const buildEnv = { ...process.env };
  delete buildEnv.DIFFICULTY_MOCK_ENABLED;
  await run("npx", ["next", "build"], buildEnv);
  console.log("  ok next build");

  let server = startServer(true);
  const stop = async () => {
    await server.shutdown();
  };
  process.on("exit", () => {
    void stop();
  });
  process.on("SIGINT", () => {
    void stop().then(() => process.exit(1));
  });

  try {
    await waitForServer(server, `${BASE}/api/difficulty`);
    console.log("\nChecks with DIFFICULTY_MOCK_ENABLED=true:");
    await runEnabledChecks();

    await server.shutdown();
    await waitForPortFree();

    server = startServer(false);
    await waitForServer(server, `${BASE}/api/difficulty`);
    console.log("\nChecks with DIFFICULTY_MOCK_ENABLED=false:");
    await runDisabledChecks();

    if (process.exitCode) {
      console.error("\nMock difficulty check failed");
      console.error(server.getLogs().slice(-2000));
      await server.shutdown();
      process.exit(1);
    }

    console.log("\nMock difficulty check passed");
    await server.shutdown();
    process.exit(0);
  } finally {
    await server.shutdown();
  }
}

main().catch((err) => {
  console.error(err);
  process.exit(1);
});
