#!/usr/bin/env bash
# Helm waits only for the controller. The listener starts once GitHub has accepted the app's credentials, so a missing
# listener after three minutes usually means that GitHub refused them. Run: ./wait-for-listener.sh [scale set name]
set -euo pipefail
listener="app.kubernetes.io/component=runner-scale-set-listener,actions.github.com/scale-set-name=${1:-k3s}"
pause="${PAUSE_SECONDS:-10}"
for attempt in $(seq 1 18); do
  phase=$(kubectl --request-timeout=20s -n runners-system get pods -l "$listener" -o jsonpath='{.items[*].status.phase}' 2>/dev/null || true)
  if [[ "$phase" == Running ]]; then echo "the listener is running"; exit 0; fi
  echo "listener: ${phase:-no pod} (attempt $attempt of 18)"
  sleep "$pause"
done
echo "The listener is not running. Errors from the controller:" >&2
kubectl --request-timeout=20s -n runners-system logs deploy/arc-gha-rs-controller --tail=40 | grep -iE 'error|fail' >&2 || true
exit 1
