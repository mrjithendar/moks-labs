# Required topology spread for two replicas and the seo-flow CronJob spec, on an emulated Kubernetes

Compares the commands and code of one article with what it says about them:

- With whenUnsatisfiable DoNotSchedule, matchLabelKeys pod-template-hash and nodeTaintsPolicy Honor, the two replicas are accepted and land on different nodes
- The stored Deployment keeps whenUnsatisfiable DoNotSchedule
- The trigger CronJob with schedule 10 6 * * *, timeZone Etc/UTC, concurrencyPolicy Forbid, backoffLimit 2 and activeDeadlineSeconds 600 is accepted and stored as written

It holds no program of its own: `steps.py`, the same file in every such test, runs the `kubectl` commands of `steps.json`. The control plane is real. The nodes and pods are emulated, so nothing runs inside a pod.

Run it with `python3 steps.py`. It takes about 3 minutes.
