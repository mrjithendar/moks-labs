#!/usr/bin/env bash
# Fails until values.yaml names the image that image/Dockerfile builds: its runner version plus a hash of the file.
# So a changed Dockerfile can never reuse a tag that a node has already pulled. Prints the image when all is well.
set -euo pipefail
cd "$(dirname "$0")"
name="${RUNNER_IMAGE:-ghcr.io/example-org/runner}"
runner=$(sed -nE 's#^FROM ghcr\.io/actions/actions-runner:([0-9.]+)$#\1#p' image/Dockerfile)
[[ -n "$runner" ]] || { echo "image/Dockerfile: FROM must be ghcr.io/actions/actions-runner:<version>" >&2; exit 1; }
want="$name:$runner-$(sha256sum image/Dockerfile | cut -c1-12)"
# sort -u: the init container and the runner name the same image, and both must match.
have=$(awk -v name="$name:" '$1 == "image:" && index($2, name) == 1 {print $2}' values.yaml | sort -u)
[[ "$have" == "$want" ]] || { echo "values.yaml: the runner image must be $want, not ${have:-missing}" >&2; exit 1; }
echo "$want"
