import { afterEach, describe, expect, it } from "vitest";
import { cleanup, render } from "@testing-library/react";
import { StarRating } from "../StarRating";
import { STAR_LEVELS } from "@/lib/ui/tokens";

afterEach(() => cleanup());

describe("StarRating", () => {
  it("renders all 9 half-star levels with a11y '5 is safest'", () => {
    for (const stars of STAR_LEVELS) {
      const { unmount, getByLabelText, getByText } = render(
        <StarRating state={{ kind: "rated", stars }} size="compact" />,
      );
      const spoken = Number.isInteger(stars) ? String(stars) : String(stars);
      expect(
        getByLabelText(`Safety rating ${spoken} out of 5 (5 is safest)`),
      ).toBeTruthy();
      expect(getByText(stars.toFixed(1))).toBeTruthy();
      unmount();
    }
  });

  it("renders outside-coverage not enough data", () => {
    const { getByText } = render(
      <StarRating
        state={{ kind: "notEnoughData", hint: "outsideCoverage" }}
        size="compact"
      />,
    );
    expect(getByText("Not enough data")).toBeTruthy();
    expect(getByText("Outside our coverage area")).toBeTruthy();
  });

  it("renders tryAgain not enough data", () => {
    const { getByText } = render(
      <StarRating
        state={{ kind: "notEnoughData", hint: "tryAgain" }}
        size="regular"
      />,
    );
    expect(getByText("Not enough data")).toBeTruthy();
    expect(getByText("Couldn't load. Try again.")).toBeTruthy();
  });

  it("renders loading skeleton without star glyphs", () => {
    const { container } = render(
      <StarRating state={{ kind: "loading" }} size="compact" />,
    );
    expect(
      container.querySelector('[data-difficulty-state="loading"]'),
    ).toBeTruthy();
    expect(container.querySelectorAll("svg")).toHaveLength(0);
  });
});
