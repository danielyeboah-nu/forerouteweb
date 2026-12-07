# contracts/difficulty

**Boundary:** single source of truth for `POST /api/difficulty` request and response shapes.

- Authoritative JSON Schema lives in `schema/`.
- TypeScript and Swift types are **generated** into `generated/` — do not hand-edit them.
- Example payloads in `examples/` drive contract tests (valid must pass, invalid must fail).
- Web and iOS clients consume generated types; neither owns a forked schema.

```bash
# From repo root — regenerates TS + Swift from the schema (one command).
./contracts/difficulty/generate.sh
```

CI fails if the schema changes without regenerating types (drift check).
