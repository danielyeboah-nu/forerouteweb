#!/usr/bin/env node
/**
 * Validate contracts/difficulty/examples against the v1 JSON Schema.
 * Valid payloads must pass; invalid payloads must fail.
 */
import fs from "node:fs";
import path from "node:path";
import { fileURLToPath } from "node:url";
import Ajv from "ajv";
import addFormats from "ajv-formats";

const __dirname = path.dirname(fileURLToPath(import.meta.url));
const root = path.resolve(__dirname, "..");

const requestSchema = JSON.parse(
  fs.readFileSync(path.join(root, "schema", "request.schema.json"), "utf8")
);
const responseSchema = JSON.parse(
  fs.readFileSync(path.join(root, "schema", "response.schema.json"), "utf8")
);
const errorSchema = JSON.parse(
  fs.readFileSync(path.join(root, "schema", "error.schema.json"), "utf8")
);

const ajv = new Ajv({ allErrors: true, strict: false });
addFormats(ajv);

const validateRequest = ajv.compile(requestSchema);
const validateResponse = ajv.compile(responseSchema);
const validateError = ajv.compile(errorSchema);

function kindFor(filename) {
  if (filename.startsWith("request-")) return "request";
  if (filename.startsWith("response-")) return "response";
  if (filename.startsWith("error-")) return "error";
  throw new Error(`Unrecognized example name: ${filename}`);
}

function validateFile(filePath) {
  const name = path.basename(filePath);
  const payload = JSON.parse(fs.readFileSync(filePath, "utf8"));
  const kind = kindFor(name);
  const validate =
    kind === "request" ? validateRequest : kind === "response" ? validateResponse : validateError;
  const ok = validate(payload);
  return { name, kind, ok, errors: validate.errors };
}

const validDir = path.join(root, "examples", "valid");
const invalidDir = path.join(root, "examples", "invalid");

const validFiles = fs.readdirSync(validDir).filter((f) => f.endsWith(".json"));
const invalidFiles = fs.readdirSync(invalidDir).filter((f) => f.endsWith(".json"));
const total = validFiles.length + invalidFiles.length;

if (total < 20) {
  console.error(`Need at least 20 example payloads; found ${total}`);
  process.exit(1);
}

let failed = 0;

console.log(`Validating ${validFiles.length} valid examples (must pass)...`);
for (const f of validFiles) {
  const result = validateFile(path.join(validDir, f));
  if (!result.ok) {
    failed += 1;
    console.error(`FAIL (expected valid): ${f}`);
    console.error(result.errors);
  } else {
    console.log(`  ok  ${f}`);
  }
}

console.log(`Validating ${invalidFiles.length} invalid examples (must fail)...`);
for (const f of invalidFiles) {
  const result = validateFile(path.join(invalidDir, f));
  if (result.ok) {
    failed += 1;
    console.error(`FAIL (expected invalid): ${f} unexpectedly passed`);
  } else {
    console.log(`  ok  ${f} (rejected)`);
  }
}

const requiredInvalid = [
  "response-stars-not-half-step.json",
  "response-null-stars-reason-ok.json",
  "response-stars-with-non-ok-reason.json",
  "response-per-segment-stars.json",
  "response-stars-with-coverage-below-threshold.json",
  "response-out-of-coverage-with-high-coverage.json",
];
for (const name of requiredInvalid) {
  if (!invalidFiles.includes(name)) {
    console.error(`Missing required invalid example: ${name}`);
    failed += 1;
  }
}

const requiredValid = [
  "response-coverage-boundary-0-80.json",
  "response-coverage-boundary-0-79.json",
];
for (const name of requiredValid) {
  if (!validFiles.includes(name)) {
    console.error(`Missing required valid boundary example: ${name}`);
    failed += 1;
  }
}

if (failed > 0) {
  console.error(`\n${failed} example check(s) failed`);
  process.exit(1);
}

console.log(`\nAll ${total} example payloads behaved as expected.`);
