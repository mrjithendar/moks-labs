# Pod Security modes, a bad Deployment's missing replicas, NetworkPolicy listing and RBAC rights, on an emulated Kubernetes

Compares the commands and code of one article with what it says about them:

- A namespace labeled warn and audit restricted still allows a violating pod and shows the user a warning
- With enforce restricted the API server rejects a pod that violates the standard
- A Deployment whose template violates the standard is still accepted, with a warning: enforce applies only to the pods it creates
- That Deployment's ReplicaSet then fails to create pods, so no replicas appear
- The article's default-deny and allow-dns NetworkPolicies apply and kubectl get networkpolicy -A lists what is written down
- kubectl get clusterrolebindings -o wide shows which service accounts hold cluster-wide roles
- kubectl auth can-i --list shows what one service account may do in its own namespace
- The service account cannot create pods: RBAC says who may create pods, not what kind
- A pod of a service account with automountServiceAccountToken false gets no token by default
- Setting automountServiceAccountToken true in the pod's own spec wins over the service account's false

It holds no program of its own: `steps.py`, the same file in every such test, runs the `kubectl` commands of `steps.json`. The control plane is real. The nodes and pods are emulated, so nothing runs inside a pod.

Run it with `python3 steps.py`. It takes about 5 minutes.
