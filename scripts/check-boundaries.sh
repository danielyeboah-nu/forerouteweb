#!/usr/bin/env bash
# Fail on web UI → ml/ imports and on a second scoring copy under ios/.
set -euo pipefail

ROOT="$(cd "$(dirname "$0")/.." && pwd)"
cd "$ROOT"
FAILED=0

echo "==> Checking UI tokens stay in sync"
"$ROOT/scripts/check-ui-tokens.sh"

echo "==> Checking web UI does not import from ml/"
UI_PATHS=(web/components web/app)
# Exclude API route handlers — they may later call scoring via web/lib/difficulty only.
if command -v rg >/dev/null 2>&1; then
  MATCHES="$(rg -n --glob '!**/api/**' -e "from ['\"][^'\"]*ml/" -e "require\\(['\"][^'\"]*ml/" "${UI_PATHS[@]}" || true)"
else
  MATCHES="$(grep -RIn --exclude-dir=api -E "from ['\"][^'\"]*ml/|require\\(['\"][^'\"]*ml/" "${UI_PATHS[@]}" || true)"
fi
if [[ -n "${MATCHES}" ]]; then
  echo "ERROR: web UI must not import from ml/:" >&2
  echo "${MATCHES}" >&2
  FAILED=1
else
  echo "OK: no web UI → ml/ imports"
fi

echo "==> Checking ios/ has no local difficulty scoring / star-mapping copy"
# Allowed: DifficultyAPI (client + generated types), DifficultyUI (render stars/reason).
# Forbidden: local scorers, star mappers, probability→stars logic, ml model ports.
SCORING_HITS=""
if [[ -d ios ]]; then
  if command -v rg >/dev/null 2>&1; then
    SCORING_HITS="$(rg -n -i \
      -e 'star[_-]?thresholds' \
      -e 'scoreToStars' \
      -e 'mapProbability' \
      -e 'DifficultyScorer' \
      -e 'StarMapper' \
      -e 'prior_year_crash_count' \
      -e 'mlflow' \
      --glob '*.swift' \
      ios || true)"
  else
    SCORING_HITS="$(grep -RIn -E 'star[_-]?thresholds|scoreToStars|mapProbability|DifficultyScorer|StarMapper|prior_year_crash_count|mlflow' ios --include='*.swift' || true)"
  fi
fi
if [[ -n "${SCORING_HITS}" ]]; then
  echo "ERROR: scoring / star-mapping implementation must not live under ios/:" >&2
  echo "${SCORING_HITS}" >&2
  FAILED=1
else
  echo "OK: no scoring copy under ios/"
fi

exit "${FAILED}"
