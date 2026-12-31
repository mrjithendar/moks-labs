# ARC tuning claims about scheduler behavior, image pull policy defaults, pod priority and topology spread, on an emulated Kubernetes

Compares the commands and code of one article with what it says about them:

- A container with a fixed image tag gets imagePullPolicy IfNotPresent, and :latest or no tag gets Always, when no policy is set
- The scheduler adds a sidecar's CPU request to the app container's: 1 CPU plus 1.5 CPU leaves a 2-CPU node and the pod stays Pending with Insufficient cpu
- When the summed sidecar and container requests fit (1.5 CPU), the pod is placed
- A plain init container's larger request is used on its own, not added: a 2-CPU init container with a 1.5-CPU app container still fits a 2-CPU node
- A pod without a priority class has priority 0, and a pod with a class of value -10 has priority -10
- When a node is freed, the scheduler places the priority-0 application pod before the negative-priority runner pod
- With maxSkew 2 and minDomains 4 on three nodes, a node holding two matching pods cannot take a third: the seventh pod stays Pending on a FailedScheduling event about spread constraints

It holds no program of its own: `steps.py`, the same file in every such test, runs the `kubectl` commands of `steps.json`. The control plane is real. The nodes and pods are emulated, so nothing runs inside a pod.

Run it with `python3 steps.py`. It takes about 4 minutes.
