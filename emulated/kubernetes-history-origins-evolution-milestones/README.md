# Deployment self-healing, stable API groups and Pod Security levels from the Kubernetes history article, on an emulated Kubernetes

Compares the commands and code of one article with what it says about them:

- A Deployment from the article's manifest with replicas 3 reaches three ready Pods
- Delete one Pod and the ReplicaSet controller creates a replacement so three are ready again
- Deployments, ReplicaSets, DaemonSets and StatefulSets are served from apps/v1
- Job and CronJob are served from batch/v1
- CustomResourceDefinitions are served as a stable API
- PodSecurityPolicy no longer exists in the policy API group
- Pod Security Admission applies per namespace: a Pod violating the restricted level is refused in a restricted namespace and accepted in a privileged one

It holds no program of its own: `steps.py`, the same file in every such test, runs the `kubectl` commands of `steps.json`. The control plane is real. The nodes and pods are emulated, so nothing runs inside a pod.

Run it with `python3 steps.py`. It takes about 2 minutes.
