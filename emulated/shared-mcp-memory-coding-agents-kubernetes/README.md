# Rollout availability, PDB unhealthy-pod eviction during node drains, and StatefulSet volume retention, on an emulated Kubernetes

Compares the commands and code of one article with what it says about them:

- With maxUnavailable 0 and maxSurge 1, old pods stay up, ready and available while a replacement never passes readiness, so the Service never loses its ready endpoints
- With no unhealthyPodEvictionPolicy specified the default IfHealthyBudget makes an unhealthy pod count against the budget, so allowedDisruptions is 0 and a node drain waits for the unready pod instead of evicting it
- With maxUnavailable 1 and unhealthyPodEvictionPolicy AlwaysAllow a node drain completes even with an unready pod
- Scaling a StatefulSet down does not delete its volumes by default

It holds no program of its own: `steps.py`, the same file in every such test, runs the `kubectl` commands of `steps.json`. The control plane is real. The nodes and pods are emulated, so nothing runs inside a pod.

Run it with `python3 steps.py`. It takes about 3 minutes.
