# Deployment rollout defaults, revisions, stalled rollouts and rollout undo and pause, on an emulated Kubernetes

Compares the commands and code of one article with what it says about them:

- A Deployment with no strategy in its manifest gets the default strategy type RollingUpdate
- Scaling a Deployment does not trigger a rollout; the rollout history is unchanged
- A change to the Pod template triggers a rollout and creates a new revision
- After a rollout the old ReplicaSet is scaled down while the new one holds the replicas
- A rolling update runs several versions of the application at the same time
- Kubernetes takes no action on a stalled Deployment other than reporting the reason ProgressDeadlineExceeded
- kubectl rollout undo rolls back and each rollback updates the Deployment's revision
- kubectl rollout undo with --to-revision rolls back to that chosen revision
- A paused Deployment cannot be rolled back until it is resumed
- After resuming, the Deployment can be rolled back again

It holds no program of its own: `steps.py`, the same file in every such test, runs the `kubectl` commands of `steps.json`. The control plane is real. The nodes and pods are emulated, so nothing runs inside a pod.

Run it with `python3 steps.py`. It takes about 3 minutes.
