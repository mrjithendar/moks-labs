# Read-only RBAC guardrails for a coding agent ServiceAccount, checked with kubectl auth can-i and a denied write, on an emulated Kubernetes

Compares the commands and code of one article with what it says about them:

- kubectl auth can-i answers yes for get pods and get pods with --subresource=log as the ServiceAccount in demo
- kubectl auth can-i answers no for get secrets, create pods and delete deployments as the ServiceAccount in demo
- getting pods in kube-system as the ServiceAccount is denied, because a Role grants nothing outside demo
- kubectl auth can-i --list shows the pods and deployments grants and no secrets grant
- a delete attempt as the ServiceAccount is refused by the API server with a Forbidden error and the Deployment is unchanged

It holds no program of its own: `steps.py`, the same file in every such test, runs the `kubectl` commands of `steps.json`. The control plane is real. The nodes and pods are emulated, so nothing runs inside a pod.

Run it with `python3 steps.py`. It takes about 2 minutes.
