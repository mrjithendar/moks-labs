#!/usr/bin/env bash
# Runs a test for a new article the way the lab desktop does: its tools at the desktop's versions, in the closed box (no
# network, no files but its own).   checks/trial.sh FOLDER
set -euo pipefail
here="$(cd "$(dirname "$0")/.." && pwd)"
folder="$(realpath "$1")"
sudo python3 -I "$here/checks/tools.py" "$folder"
work="$(mktemp -d)"
trap 'rm -rf "$work"' EXIT
/usr/bin/python3 -I "$here/checks/box.py" exec --work "$work" --read "$here/checks" --read "$folder" -- \
  env TMPDIR="$work" PATH=/usr/local/bin:/usr/bin:/bin python3 -I "$here/checks/commands.py" "$folder"
