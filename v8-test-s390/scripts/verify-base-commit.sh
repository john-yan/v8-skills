#!/bin/bash
# Verify that the local HEAD matches the remote container's HEAD.
# Usage: verify-base-commit.sh <HOST> <CTR>
set -euo pipefail

HOST="${1:?Usage: verify-base-commit.sh <HOST> <CTR>}"
CTR="${2:-johnyan}"

LOCAL_HEAD=$(git rev-parse HEAD)
REMOTE_HEAD=$(ssh "$HOST" "docker exec $CTR bash -c 'cd /workdir/v8 && git rev-parse HEAD'")

echo "Local:  $LOCAL_HEAD"
echo "Remote: $REMOTE_HEAD"

if [ "$LOCAL_HEAD" = "$REMOTE_HEAD" ]; then
  echo "OK: matched"
else
  echo "MISMATCH: need to sync base commit"
  exit 1
fi
