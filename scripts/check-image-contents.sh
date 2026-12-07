#!/usr/bin/env bash
# RM-3: build a context-mirror image and fail if any new_england path is present.
set -euo pipefail

ROOT="$(cd "$(dirname "$0")/.." && pwd)"
cd "$ROOT"

IMAGE_TAG="${IMAGE_TAG:-foreroute-image-content-check:local}"

echo "==> Building content-check image (mirrors web + model COPY surfaces)"
docker build \
  --file .github/docker/content-check.Dockerfile \
  --tag "$IMAGE_TAG" \
  .

echo "==> Listing paths under /check"
docker run --rm --entrypoint find "$IMAGE_TAG" /check -print | sort | tee /tmp/foreroute-image-contents.txt

echo "==> Asserting Boston lookups are present for the web surface"
grep -q '/check/web-ml-data/boston_recent_crashes.json' /tmp/foreroute-image-contents.txt
grep -q '/check/web-ml-data/verdict_thresholds.json' /tmp/foreroute-image-contents.txt

echo "==> Failing if ml/data/new_england appears anywhere in the image"
if grep -E 'new_england' /tmp/foreroute-image-contents.txt; then
  echo "ERROR: new_england paths found in image contents" >&2
  exit 1
fi

echo "OK: no new_england paths; Boston lookups present"
