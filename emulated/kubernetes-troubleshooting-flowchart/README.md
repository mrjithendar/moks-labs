# A Kubernetes troubleshooting chart's checks: refused pods, Pending pods and hidden broken rollouts, on an emulated Kubernetes

Compares the commands and code of one article with what it says about them:

- A Deployment is accepted under an enforced restricted Pod Security level but its pods are refused, no pod row appears, and a FailedCreate event says 'violates PodSecurity'
- Fixing the pod template to meet the rule makes the pod appear and the Deployment becomes fully ready
- A full ResourceQuota keeps the ReplicaSet from creating a pod, so scaling to two still leaves only one pod running, with a FailedCreate event saying 'exceeded quota'
- Lifting the quota makes the missing pod appear without another rollout
- A pod whose CPU request fits no node stays Pending with no NODE, and a FailedScheduling event says 'Insufficient cpu'
- Lowering the request with kubectl set resources fills NODE and the pod becomes ready
- A node affinity no node matches keeps the pod Pending with no NODE, and the FailedScheduling event names the affinity
- Labeling a node with the wanted key schedules the pod and it becomes ready
- During a rolling update whose new pod never becomes ready, the old pod keeps serving, so READY still shows 1/1 while the new revision is broken
- kubectl rollout status reports 'successfully rolled out' when the rollout completes
- kubectl rollout undo restores the last working revision and the Deployment returns to one ready pod

It holds no program of its own: `steps.py`, the same file in every such test, runs the `kubectl` commands of `steps.json`. The control plane is real. The nodes and pods are emulated, so nothing runs inside a pod.

Run it with `python3 steps.py`. It takes about 3 minutes.
