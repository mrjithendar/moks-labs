# Rollout availability, PDB unhealthy-pod eviction during node drains, and StatefulSet volume retention, on an emulated Kubernetes

Compares the commands and code of one article with what it says about them:

- With maxUnavailable 0 and maxSurge 1, old pods stay up and available while a replacement never passes readiness, and the Service keeps its ready endpoints
- By default (IfHealthyBudget) an unready pod counts against the budget: allowedDisruptions is 0
- With the default policy a node drain waits for the unready pod instead of evicting it
- With unhealthyPodEvictionPolicy AlwaysAllow the drain completes even with an unready pod
- Scaling a StatefulSet down does not delete its volumes by default

It holds no program of its own: `steps.py`, the same file in every such test, runs the `kubectl` commands of `steps.json`. The control plane is real. The nodes and pods are emulated, so nothing runs inside a pod.

Run it with `python3 steps.py`. It takes about 6 minutes.
