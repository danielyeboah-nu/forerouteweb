# contracts/ui

**Boundary:** shared UI tokens for web and iOS (FR-17 / Drive Stack).

`tokens.json` is the single source for colours, star glyph paths, size variants, copy strings, and distance formatting. It is not part of the difficulty API schema (`contracts/difficulty/`).

Web consumes these values via `web/lib/ui/tokens.ts` and CSS variables in `web/app/globals.css`. Do not invent parallel colour or star-scale constants in UI components.
