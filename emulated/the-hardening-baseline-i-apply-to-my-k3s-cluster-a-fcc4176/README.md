# Pod Security modes, a bad Deployment's missing replicas, NetworkPolicy listing and RBAC rights, on an emulated Kubernetes

Compares the commands and code of one article with what it says about them:

- A namespace labeled warn=restricted still allows a violating pod and shows the user a warning
- With enforce=restricted the API server rejects a pod that violates the standard
- A bad Deployment is still accepted with a warning: warn checks workload resources, enforce only the pods they create
- The Deployment's ReplicaSet then fails to create pods, so no replicas appear
- The article's default-deny and allow-dns NetworkPolicies apply, and kubectl get networkpolicy -A lists what is written down
- kubectl get clusterrolebindings -o wide shows which service accounts hold cluster-wide roles
- kubectl auth can-i --list shows what one service account may do in its own namespace
- The service account cannot create pods: RBAC says who may create pods, not what kind
- The service account is stored with automountServiceAccountToken false
- Setting automountServiceAccountToken true in the pod's own spec wins over the service account's false

It holds no program of its own: `steps.py`, the same file in every such test, runs the `kubectl` commands of `steps.json`. The control plane is real. The nodes and pods are emulated, so nothing runs inside a pod.

Run it with `python3 steps.py`. It takes about 5 minutes.
