# docs

**Boundary:** product and engineering documentation that is not owned by a single code module (architecture notes, runbooks, acceptance notes).

Module-specific READMEs stay next to their code (`contracts/`, `ml/`, `web/lib/difficulty/`, `ios/`, …).

| Doc | What |
|---|---|
| `difficulty-mock-fixtures.md` | Mock `POST /api/difficulty` fixture ids for iOS/QA |
| `cloud-run-staging-production.md` | Staging vs production Cloud Run, GitHub Environment `production`, GCP permissions (placeholders) |
| `star-rating-spec.md` | FR-17 StarRating / Drive Stack design spec (v0.4, `higher_stars_safer`) |
| `../contracts/ui/tokens.json` | Shared UI tokens (web + iOS); mirrored at `web/lib/ui/tokens.json` |
