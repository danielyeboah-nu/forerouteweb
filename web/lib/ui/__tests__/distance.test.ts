import { describe, expect, it } from "vitest";
import { formatDistance } from "../distance";

describe("formatDistance", () => {
  it("formats miles with one decimal", () => {
    expect(formatDistance(11748)).toBe("7.3 mi");
    expect(formatDistance(10943)).toBe("6.8 mi");
  });

  it("formats short distances in feet", () => {
    expect(formatDistance(80)).toMatch(/ft$/);
  });
});
