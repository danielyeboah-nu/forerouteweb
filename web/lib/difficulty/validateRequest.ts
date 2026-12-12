import Ajv, { type ErrorObject, type ValidateFunction } from "ajv";
import addFormats from "ajv-formats";
import requestSchema from "./schemas/request.schema.json";
import type { DifficultyRequest } from "./contract";

const ajv = new Ajv({ allErrors: true, strict: false });
addFormats(ajv);

const validateFn: ValidateFunction = ajv.compile(requestSchema);

export type RequestValidationFailure = {
  ok: false;
  errors: ErrorObject[];
  message: string;
  details: string[];
  code: "invalid_request" | "invalid_geometry";
};

export type RequestValidationSuccess = {
  ok: true;
  value: DifficultyRequest;
};

function isGeometryFailure(details: string[]): boolean {
  return details.some((d) => {
    if (/additional properties/i.test(d)) return false;
    return /polyline|\/start|\/end|\/lng|\/lat|geometry/i.test(d);
  });
}

export function validateDifficultyRequest(
  body: unknown
): RequestValidationSuccess | RequestValidationFailure {
  if (validateFn(body)) {
    return { ok: true, value: body as DifficultyRequest };
  }
  const errors = validateFn.errors ?? [];
  const details = errors.map((e) => `${e.instancePath || "/"} ${e.message ?? "invalid"}`.trim());
  const geometry = isGeometryFailure(details);
  return {
    ok: false,
    errors,
    code: geometry ? "invalid_geometry" : "invalid_request",
    message: geometry
      ? "Request geometry is invalid"
      : "Request body failed difficulty request schema validation",
    details,
  };
}
