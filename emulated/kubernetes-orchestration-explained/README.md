# Kubernetes orchestration: Pod replacement, node drain, PDB-blocked eviction and a stalled rollout, on an emulated Kubernetes

Compares the commands and code of one article with what it says about them:

- A Deployment with replicas: 3 runs three ready Pods spread over both worker nodes.
- Deleting a Pod makes the ReplicaSet create a replacement under a new name, so three Pods are ready again.
- kubectl drain --ignore-daemonsets empties a node and marks it unschedulable, and the evicted Pods are rescheduled to the other node.
- kubectl uncordon makes the node schedulable again.
- A drain whose evictions would violate a PodDisruptionBudget is refused with a disruption-budget error.
- A rolling update of three replicas is bounded to one extra Pod: 4 Pods total, 1 updated, while the 3 old Pods stay ready.
- A stuck rollout makes kubectl rollout status print 'Waiting for rollout to finish' and then exit with status 1 once the progress deadline is exceeded.
- After the deadline the Deployment gets a Progressing condition with status False and reason ProgressDeadlineExceeded, and Kubernetes takes no other action.
- kubectl rollout history lists the kept revisions, and revision 2 shows the bad image tag.
- kubectl rollout undo restores the previous Pod template but not replica counts changed in between.
- Scaling a Deployment does not trigger a new rollout revision and does not replace the existing Pods.

It holds no program of its own: `steps.py`, the same file in every such test, runs the `kubectl` commands of `steps.json`. The control plane is real. The nodes and pods are emulated, so nothing runs inside a pod.

Run it with `python3 steps.py`. It takes about 4 minutes.
