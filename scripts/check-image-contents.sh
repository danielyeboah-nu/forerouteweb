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

echo "==> Failing if ml/data/new_england data tree appears in the image"
# Match the dataset directory only — training helper scripts may contain
# "new_england" in their filenames and are allowed in the model image.
if grep -E '/data/new_england(/|$)' /tmp/foreroute-image-contents.txt; then
  echo "ERROR: ml/data/new_england dataset paths found in image contents" >&2
  exit 1
fi

echo "OK: no ml/data/new_england dataset paths; Boston lookups present"
