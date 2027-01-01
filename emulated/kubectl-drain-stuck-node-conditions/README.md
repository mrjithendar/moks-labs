# kubectl drain blocked by a PodDisruptionBudget, and what it leaves on the node, on an emulated Kubernetes

Compares the commands and code of one article with what it says about them:

- A drain of a node holding a deployment's only pod, with a PDB requiring minAvailable 1, cannot evict that pod and fails at its timeout
- After the blocked drain the node stays cordoned, shown as SchedulingDisabled
- After the blocked drain the pod stays on the node
- Deleting the PDB allows the drain to succeed
- After the successful drain no deployment pods remain on the node
- DaemonSet-managed pods remain on the node after a successful drain with --ignore-daemonsets
- A drain without --ignore-daemonsets will not proceed on a node with DaemonSet-managed pods

It holds no program of its own: `steps.py`, the same file in every such test, runs the `kubectl` commands of `steps.json`. The control plane is real. The nodes and pods are emulated, so nothing runs inside a pod.

Run it with `python3 steps.py`. It takes about 4 minutes.
