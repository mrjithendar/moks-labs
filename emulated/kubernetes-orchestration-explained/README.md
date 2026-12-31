# Kubernetes orchestration: Pod replacement, node drain, a PDB-blocked drain and a stalled rollout, on an emulated Kubernetes

Compares the commands and code of one article with what it says about them:

- A Deployment with three replicas runs three ready Pods.
- Deleting a Pod makes the ReplicaSet create a replacement with a new name, so three are ready again.
- kubectl drain empties and cordons a node, and the evicted Pods are rescheduled elsewhere.
- After uncordon the node is schedulable again.
- A drain whose evictions would violate a PodDisruptionBudget does not complete and exits 1, and the Pods are not evicted.
- A stuck rollout of three replicas is bounded to four Pods: one new, three old still ready.
- Once the progress deadline is exceeded, rollout status exits 1 and the Deployment gets a Progressing condition, status False, reason ProgressDeadlineExceeded, with no other action taken.
- Rollout history lists the kept revisions and revision 2 shows the bad image tag.
- Rollout undo restores the previous Pod template but not replica counts changed in between.
- Scaling does not create a rollout revision and does not replace the existing Pods.

It holds no program of its own: `steps.py`, the same file in every such test, runs the `kubectl` commands of `steps.json`. The control plane is real. The nodes and pods are emulated, so nothing runs inside a pod.

Run it with `python3 steps.py`. It takes about 4 minutes.
