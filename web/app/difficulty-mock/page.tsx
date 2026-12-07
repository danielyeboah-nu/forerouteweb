import { notFound } from "next/navigation";
import { isDifficultyMockEnabled } from "@/lib/difficulty/mockEnabled";
import { DifficultyMockClient } from "./DifficultyMockClient";

export default function DifficultyMockPage() {
  if (!isDifficultyMockEnabled()) {
    notFound();
  }
  return <DifficultyMockClient />;
}
