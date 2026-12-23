import { describe, expect, it } from "vitest";
import { crashHighlightColors } from "../crashMapColors";
import { COLOR, STRINGS } from "@/lib/ui/tokens";

describe("crash map highlight colors + legend (CS-3)", () => {
  it("uses brand.pin core and brand.pin.stroke navy casing in both schemes", () => {
    const light = crashHighlightColors("light");
    expect(light.core).toBe(COLOR.light["brand.pin"]);
    expect(light.casing).toBe(COLOR.light["brand.pin.stroke"]);
    expect(light.casing).toBe("#0e2a3f");
    expect(light.casing).not.toBe(light.core);

    const dark = crashHighlightColors("dark");
    expect(dark.core).toBe(COLOR.dark["brand.pin"]);
    expect(dark.casing).toBe(COLOR.dark["brand.pin.stroke"]);
    expect(dark.casing).toBe("#08141d");
    // Dark casing must not collapse to the amber core.
    expect(dark.casing).not.toBe(dark.core);
    expect(dark.casing).not.toBe("#f6b84a");
  });

  it("exposes the Crashy stretch legend token for map overlays", () => {
    expect(STRINGS["crashyStretches.legend"]).toBe("Crashy stretch");
  });
});
