#!/usr/bin/env bash
# Is it up, and is it this commit? Run: smoke.sh <address> <commit> [tries]
set -euo pipefail
address="$1" commit="$2" tries="${3:-30}"
for attempt in $(seq 1 "$tries"); do
  curl -fsS "$address/healthz" > /dev/null 2>&1 && break
  [[ "$attempt" == "$tries" ]] && { echo "$address never answered" >&2; exit 1; }
  sleep 1
done
running="$(curl -fsS "$address/api/health")"
grep -qF "\"commit\": \"$commit\"" <<< "$running" || { echo "expected commit $commit, got: $running" >&2; exit 1; }
echo "$address runs $commit"
