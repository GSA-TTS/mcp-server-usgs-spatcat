#!/bin/bash
# Build the Spatial Data Catalog image and publish version + latest tags to GHCR.
# Prerequisites: Docker with Buildx and an approved GHCR login with write:packages.
# Usage: bash deploy/cloudgov/build-and-push.sh [--load]
# Default output is --push; publishing requires explicit operator approval.
# Use a new [project].version for each release. No login or visibility changes.
set -euo pipefail

REPO_ROOT="$(cd "$(dirname "$0")/../.." && pwd)"
cd "$REPO_ROOT"

IMAGE="ghcr.io/gsa-tts/mcp-server-usgs-spatcat"
OUTPUT="--push"
for argument in "$@"; do
  case "$argument" in
    --load) OUTPUT="--load" ;;
    *) echo "FATAL: unknown argument: $argument" >&2; exit 1 ;;
  esac
done

for command in docker git awk; do
  if ! command -v "$command" >/dev/null 2>&1; then
    echo "FATAL: required command is unavailable: $command" >&2
    exit 1
  fi
done

# Read only the project's version, not a dependency or tooling version.
VERSION="$(awk '
  /^\[project\][[:space:]]*$/ { project = 1; next }
  /^\[/ { project = 0 }
  project && /^version[[:space:]]*=/ {
    if (match($0, /"[^"]+"/)) print substr($0, RSTART + 1, RLENGTH - 2)
    exit
  }
' pyproject.toml)"
if [[ ! "$VERSION" =~ ^[A-Za-z0-9_][A-Za-z0-9_.-]{0,127}$ ]]; then
  echo "FATAL: could not read a valid Docker version tag from [project].version" >&2
  exit 1
fi
REVISION="$(git rev-parse HEAD)"

echo "Building ${IMAGE}:${VERSION} and :latest (linux/amd64, ${OUTPUT})"
docker buildx build \
  --platform linux/amd64 \
  --file Dockerfile \
  --label org.opencontainers.image.source=https://github.com/GSA-TTS/mcp-server-usgs-spatcat \
  --label "org.opencontainers.image.revision=${REVISION}" \
  --label "org.opencontainers.image.version=${VERSION}" \
  -t "${IMAGE}:${VERSION}" \
  -t "${IMAGE}:latest" \
  "$OUTPUT" \
  .

if [[ "$OUTPUT" == "--load" ]]; then
  echo "Loaded ${IMAGE}:${VERSION} and ${IMAGE}:latest locally; nothing was pushed."
  exit 0
fi
echo "Pushed ${IMAGE}:${VERSION} and ${IMAGE}:latest"
echo "Inspect the published digest: docker buildx imagetools inspect ${IMAGE}:${VERSION}"
echo "Deploy the immutable digest, not :latest. Retain the previous digest for rollback."
echo "Review package contents and image-pull permissions before deployment."
echo "Package visibility/access changes require separate approval by an authorized owner."
