import { describe, expect, it } from "vitest";
import { resolveMockPlace } from "../mockLookup";

describe("resolveMockPlace", () => {
  it("resolves known New England places", () => {
    expect(resolveMockPlace("Davis Square")?.name).toMatch(/Davis Square/);
    expect(resolveMockPlace("portland me")?.lat).toBeCloseTo(43.6591, 3);
    expect(resolveMockPlace("Boston")?.lng).toBeCloseTo(-71.0589, 3);
  });

  it("returns null for unknown place names (no Boston fallback)", () => {
    expect(resolveMockPlace("Atlantis")).toBeNull();
    expect(resolveMockPlace("asdfghjkl")).toBeNull();
    expect(resolveMockPlace("Somewhere Fake")).toBeNull();
    expect(resolveMockPlace("")).toBeNull();
    expect(resolveMockPlace("   ")).toBeNull();
  });
});
