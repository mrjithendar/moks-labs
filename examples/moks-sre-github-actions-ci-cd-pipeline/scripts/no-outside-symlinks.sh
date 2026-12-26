#!/usr/bin/env bash
# Argo CD refuses to render a repository with a symlink that leaves it, and then nothing in it syncs. Run from the top.
set -euo pipefail
bad=0
while IFS= read -r -d '' file; do
  link="$(readlink "$file")"
  case "$link" in /*) target="$(realpath -m "$link")" ;; *) target="$(realpath -m "$(dirname "$file")/$link")" ;; esac
  case "$target" in "$PWD"/*) ;; *) echo "a symlink that leaves the repository: $file" >&2; bad=1 ;; esac
done < <(git ls-files -sz | awk 'BEGIN {RS = ORS = "\0"} /^120000/ {sub(/^[^\t]*\t/, ""); print}')
exit "$bad"
