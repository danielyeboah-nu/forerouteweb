#!/usr/bin/env node
/**
 * Fail when request/response schemas changed without regenerating types.
 */
import { execFileSync } from "node:child_process";
import fs from "node:fs";
import path from "node:path";
import { fileURLToPath } from "node:url";
import { createHash } from "node:crypto";

const __dirname = path.dirname(fileURLToPath(import.meta.url));
const root = path.resolve(__dirname, "..");

const reqSchema = path.join(root, "schema", "request.schema.json");
const resSchema = path.join(root, "schema", "response.schema.json");
const digestPath = path.join(root, "generated", "schema.sha256");
const tsPath = path.join(root, "generated", "typescript", "difficulty.ts");
const swiftPath = path.join(root, "generated", "swift", "Difficulty.swift");

for (const p of [digestPath, tsPath, swiftPath]) {
  if (!fs.existsSync(p)) {
    console.error(`Missing generated artifact: ${path.relative(root, p)}`);
    console.error("Run: ./contracts/difficulty/generate.sh");
    process.exit(1);
  }
}

function sha256File(filePath) {
  return createHash("sha256").update(fs.readFileSync(filePath)).digest("hex");
}

const expected = [
  `${sha256File(reqSchema)}  ${path.relative(root, reqSchema)}`,
  `${sha256File(resSchema)}  ${path.relative(root, resSchema)}`,
].join("\n");

const recorded = fs.readFileSync(digestPath, "utf8").trim();
if (recorded !== expected) {
  console.error("Schema digest drift detected.");
  console.error("--- recorded ---");
  console.error(recorded);
  console.error("--- current ---");
  console.error(expected);
  console.error("Run ./contracts/difficulty/generate.sh and commit generated outputs.");
  process.exit(1);
}

const tmp = fs.mkdtempSync(path.join(root, ".drift-tmp-"));
try {
  const quicktypeBin = path.join(root, "node_modules", ".bin", "quicktype");
  if (!fs.existsSync(quicktypeBin)) {
    execFileSync("npm", ["ci"], { cwd: root, stdio: "inherit" });
  }
  const tmpTs = path.join(tmp, "difficulty.ts");
  const tmpSwift = path.join(tmp, "Difficulty.swift");
  const common = [
    "--src-lang",
    "schema",
    "--just-types",
    "--top-level",
    "DifficultyRequest",
    reqSchema,
    resSchema,
  ];
  execFileSync(quicktypeBin, ["--lang", "typescript", "--out", tmpTs, ...common], {
    stdio: "pipe",
  });
  execFileSync(
    quicktypeBin,
    ["--lang", "swift", "--struct-or-class", "struct", "--out", tmpSwift, ...common],
    { stdio: "pipe" }
  );

  if (
    fs.readFileSync(tsPath, "utf8") !== fs.readFileSync(tmpTs, "utf8") ||
    fs.readFileSync(swiftPath, "utf8") !== fs.readFileSync(tmpSwift, "utf8")
  ) {
    console.error("Generated types are out of date relative to the schema.");
    console.error("Run ./contracts/difficulty/generate.sh and commit the result.");
    process.exit(1);
  }
} finally {
  fs.rmSync(tmp, { recursive: true, force: true });
}

console.log("Contract drift check passed (schema digest + generated TS/Swift).");
