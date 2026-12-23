"use client";

import { useEffect, useState } from "react";
import { BrandLogo } from "./BrandLogo";

/** Picks light/dark lockup from prefers-color-scheme. */
export function ThemeBrandLogo({
  height = 28,
  priority = false,
}: {
  height?: number;
  priority?: boolean;
}) {
  const [surface, setSurface] = useState<"light" | "dark">("light");

  useEffect(() => {
    const mq = window.matchMedia("(prefers-color-scheme: dark)");
    const apply = () => setSurface(mq.matches ? "dark" : "light");
    apply();
    mq.addEventListener("change", apply);
    return () => mq.removeEventListener("change", apply);
  }, []);

  return <BrandLogo surface={surface} height={height} priority={priority} />;
}
