#!/usr/bin/env bash
# One line of JSON that says which commit became which digest. It is also how you roll back.
# Run: release-record.sh <component> <commit> <digest> <run id>
set -euo pipefail
[[ "$3" =~ ^sha256:[0-9a-f]{64}$ ]] || { echo "not a digest: $3" >&2; exit 1; }
printf '{"component":"%s","commit":"%s","tag":"latest","digest":"%s","run":"%s"}\n' "$1" "$2" "$3" "$4"
