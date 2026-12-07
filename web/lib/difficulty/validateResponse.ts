import Ajv, { type ValidateFunction } from "ajv";
import addFormats from "ajv-formats";
import responseSchema from "./schemas/response.schema.json";
import type { DifficultyResponse } from "./contract";

const ajv = new Ajv({ allErrors: true, strict: false });
addFormats(ajv);

const validateFn: ValidateFunction = ajv.compile(responseSchema);

export function assertValidDifficultyResponse(value: unknown): DifficultyResponse {
  if (!validateFn(value)) {
    const details = (validateFn.errors ?? [])
      .map((e) => `${e.instancePath || "/"} ${e.message ?? "invalid"}`.trim())
      .join("; ");
    throw new Error(`invalid difficulty response: ${details || "schema mismatch"}`);
  }
  return value as DifficultyResponse;
}
