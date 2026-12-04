#!/bin/bash
# Sync locally modified V8 files to a remote PPC docker container via rsync.
# Usage: sync-to-ppc.sh <HOST> <CTR>
set -euo pipefail

HOST="${1:?Usage: sync-to-ppc.sh <HOST> <CTR>}"
CTR="${2:-johnyan}"

FILES=$(git diff --name-only)
if [ -z "$FILES" ]; then
  echo "No modified files to sync."
  exit 0
fi

rsync -avR --files-from=<(echo "$FILES") . \
  --rsync-path="docker exec -i $CTR rsync" \
  "$HOST:/workdir/v8/"
