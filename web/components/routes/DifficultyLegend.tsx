"use client";

import { useEffect, useId, useRef, useState } from "react";
import { StarRating } from "@/components/difficulty/StarRating";
import { STRINGS } from "@/lib/ui/tokens";

export function DifficultyLegendLink() {
  const [open, setOpen] = useState(false);
  const panelId = useId();
  const buttonRef = useRef<HTMLButtonElement>(null);
  const panelRef = useRef<HTMLDivElement>(null);

  useEffect(() => {
    if (!open) return;
    function onKey(e: KeyboardEvent) {
      if (e.key === "Escape") {
        setOpen(false);
        buttonRef.current?.focus();
      }
    }
    function onClick(e: MouseEvent) {
      if (
        panelRef.current &&
        !panelRef.current.contains(e.target as Node) &&
        !buttonRef.current?.contains(e.target as Node)
      ) {
        setOpen(false);
      }
    }
    document.addEventListener("keydown", onKey);
    document.addEventListener("mousedown", onClick);
    return () => {
      document.removeEventListener("keydown", onKey);
      document.removeEventListener("mousedown", onClick);
    };
  }, [open]);

  return (
    <div className="fr-legend-wrap" style={{ position: "relative" }}>
      <button
        ref={buttonRef}
        type="button"
        className="fr-link-btn"
        aria-expanded={open}
        aria-controls={panelId}
        onClick={() => setOpen((v) => !v)}
      >
        {STRINGS["difficulty.legend.link"]}
      </button>
      {open ? (
        <div
          ref={panelRef}
          id={panelId}
          role="dialog"
          aria-label={STRINGS["difficulty.legend.title"]}
          className="fr-legend-popover"
        >
          <h3 className="fr-legend-title">{STRINGS["difficulty.legend.title"]}</h3>
          <p className="fr-legend-body">{STRINGS["difficulty.legend.body"]}</p>
          <ul className="fr-legend-examples">
            {(
              [
                [5, "safest / easiest"],
                [3, "middle of the scale"],
                [1, "riskiest / hardest"],
              ] as const
            ).map(([stars, label]) => (
              <li key={stars}>
                <StarRating state={{ kind: "rated", stars }} size="compact" />
                <span>{label}</span>
              </li>
            ))}
          </ul>
          <p className="fr-legend-ned">{STRINGS["difficulty.legend.notEnoughData"]}</p>
        </div>
      ) : null}
    </div>
  );
}

export function DifficultyScaleLine() {
  return (
    <p className="fr-scale-line" aria-hidden="false">
      {STRINGS["difficulty.scale.short"]}
    </p>
  );
}
