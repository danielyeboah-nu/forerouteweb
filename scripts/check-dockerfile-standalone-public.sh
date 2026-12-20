#!/usr/bin/env bash
# Ensure the web runner image copies public/ for Next.js standalone static assets.
set -euo pipefail

ROOT="$(cd "$(dirname "$0")/.." && pwd)"
DOCKERFILE="${ROOT}/Dockerfile"

if [[ ! -f "${DOCKERFILE}" ]]; then
  echo "ERROR: Dockerfile not found at ${DOCKERFILE}" >&2
  exit 1
fi

# Runner must copy builder public/ into ./public beside standalone server.js.
if ! grep -Eq \
  'COPY[[:space:]]+--from=builder([[:space:]]+--[^[:space:]]+)*[[:space:]]+/app/web/public[[:space:]]+\./public' \
  "${DOCKERFILE}"; then
  echo "ERROR: Dockerfile runner stage must copy /app/web/public to ./public for standalone" >&2
  exit 1
fi

echo "OK: Dockerfile copies public/ for Next.js standalone"
