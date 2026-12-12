#!/usr/bin/env node
/**
 * Fail when request/response/error schemas changed without regenerating types.
 */
import { execFileSync } from "node:child_process";
import fs from "node:fs";
import path from "node:path";
import { fileURLToPath } from "node:url";
import { createHash } from "node:crypto";

const __dirname = path.dirname(fileURLToPath(import.meta.url));
const root = path.resolve(__dirname, "..");
const repoRoot = path.resolve(root, "../..");

const schemas = [
  path.join(root, "schema", "request.schema.json"),
  path.join(root, "schema", "response.schema.json"),
  path.join(root, "schema", "error.schema.json"),
];
const digestPath = path.join(root, "generated", "schema.sha256");
const tsPath = path.join(root, "generated", "typescript", "difficulty.ts");
const swiftPath = path.join(root, "generated", "swift", "Difficulty.swift");
const roundtripSwift = path.join(root, "swift-roundtrip", "Sources", "Difficulty.swift");
const iosSwift = path.join(
  repoRoot,
  "ios/Packages/DifficultyAPI/Sources/DifficultyAPI/Difficulty.swift"
);
const webGenerated = path.join(repoRoot, "web/lib/difficulty/generated.ts");
const webSchemasDir = path.join(repoRoot, "web/lib/difficulty/schemas");
const webSchemaCopies = [
  path.join(webSchemasDir, "request.schema.json"),
  path.join(webSchemasDir, "response.schema.json"),
  path.join(webSchemasDir, "error.schema.json"),
];
const stampPath = path.join(root, "generated", ".generated-stamp");

for (const p of [
  digestPath,
  tsPath,
  swiftPath,
  roundtripSwift,
  iosSwift,
  webGenerated,
  stampPath,
  ...webSchemaCopies,
]) {
  if (!fs.existsSync(p)) {
    console.error(`Missing generated artifact: ${path.relative(repoRoot, p)}`);
    console.error("Run: ./contracts/difficulty/generate.sh");
    process.exit(1);
  }
}

const stamp = fs.readFileSync(stampPath, "utf8");
if (/Regenerated:|T\d{2}:\d{2}:\d{2}Z/.test(stamp)) {
  console.error(".generated-stamp must be byte-stable (no timestamp).");
  process.exit(1);
}

function sha256File(filePath) {
  return createHash("sha256").update(fs.readFileSync(filePath)).digest("hex");
}

const expected = schemas
  .map((p) => `${sha256File(p)}  ${path.relative(root, p)}`)
  .join("\n");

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
  execFileSync(
    quicktypeBin,
    [
      "--src-lang",
      "schema",
      "--lang",
      "typescript",
      "--just-types",
      "--no-date-times",
      "--top-level",
      "DifficultyRequest",
      "--out",
      tmpTs,
      ...schemas,
    ],
    { stdio: "pipe" }
  );
  execFileSync(
    quicktypeBin,
    [
      "--src-lang",
      "schema",
      "--lang",
      "swift",
      "--struct-or-class",
      "struct",
      "--coding-keys",
      "--access-level",
      "public",
      "--top-level",
      "DifficultyRequest",
      "--out",
      tmpSwift,
      ...schemas,
    ],
    { stdio: "pipe" }
  );
  execFileSync(
    "python3",
    [path.join(root, "scripts", "rename-swift-error-enum.py"), tmpSwift],
    { stdio: "pipe" }
  );

  const pairs = [
    [tsPath, tmpTs],
    [swiftPath, tmpSwift],
    [roundtripSwift, tmpSwift],
    [iosSwift, tmpSwift],
    [webGenerated, tmpTs],
  ];
  for (const [committed, fresh] of pairs) {
    if (fs.readFileSync(committed, "utf8") !== fs.readFileSync(fresh, "utf8")) {
      console.error(`Generated types are out of date: ${path.relative(repoRoot, committed)}`);
      console.error("Run ./contracts/difficulty/generate.sh and commit the result.");
      process.exit(1);
    }
  }

  const schemaPairs = [
    [webSchemaCopies[0], schemas[0]],
    [webSchemaCopies[1], schemas[1]],
    [webSchemaCopies[2], schemas[2]],
  ];
  for (const [webCopy, source] of schemaPairs) {
    if (fs.readFileSync(webCopy, "utf8") !== fs.readFileSync(source, "utf8")) {
      console.error(`Web schema copy drift: ${path.relative(repoRoot, webCopy)}`);
      console.error("Run ./contracts/difficulty/generate.sh and commit the result.");
      process.exit(1);
    }
  }
} finally {
  fs.rmSync(tmp, { recursive: true, force: true });
}

console.log("Contract drift check passed (schema digest + generated TS/Swift copies).");
