#!/usr/bin/env bash
# Keep contracts/ui/tokens.json and the web mirror identical.
set -euo pipefail

ROOT="$(cd "$(dirname "$0")/.." && pwd)"
SRC="$ROOT/contracts/ui/tokens.json"
DST="$ROOT/web/lib/ui/tokens.json"

if [[ ! -f "$SRC" ]]; then
  echo "ERROR: missing $SRC" >&2
  exit 1
fi
if [[ ! -f "$DST" ]]; then
  echo "ERROR: missing web mirror $DST" >&2
  exit 1
fi

if ! cmp -s "$SRC" "$DST"; then
  echo "ERROR: web/lib/ui/tokens.json drifts from contracts/ui/tokens.json" >&2
  echo "Copy contracts/ui/tokens.json → web/lib/ui/tokens.json and commit both." >&2
  diff -u "$SRC" "$DST" || true
  exit 1
fi

echo "OK: UI tokens in sync"
