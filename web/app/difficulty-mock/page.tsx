import { notFound } from "next/navigation";
import { isDifficultyMockEnabled } from "@/lib/difficulty/mockEnabled";
import { DifficultyMockClient } from "./DifficultyMockClient";

/** Read DIFFICULTY_MOCK_ENABLED at request time (not bake into a static 404). */
export const dynamic = "force-dynamic";

export default function DifficultyMockPage() {
  if (!isDifficultyMockEnabled()) {
    notFound();
  }
  return <DifficultyMockClient />;
}
