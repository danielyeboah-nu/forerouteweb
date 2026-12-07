/** Mock difficulty API + QA page are gated on this exact string. */
export function isDifficultyMockEnabled(): boolean {
  return process.env.DIFFICULTY_MOCK_ENABLED === "true";
}
