#!/usr/bin/env bash
# Points latest back at an earlier build. Restart the Deployment afterwards. Run: rollback.sh <image> <release record>
set -euo pipefail
digest="$(python3 -c 'import json, sys; print(json.load(open(sys.argv[1]))["digest"])' "$2")"
[[ "$digest" =~ ^sha256:[0-9a-f]{64}$ ]] || { echo "not a digest: $digest" >&2; exit 1; }
docker buildx imagetools create --tag "$1:latest" "$1@$digest"
