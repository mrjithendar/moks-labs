# Read-only RBAC guardrails for a coding agent ServiceAccount, checked with kubectl auth can-i and a denied write, on an emulated Kubernetes

Compares the commands and code of one article with what it says about them:

- The ServiceAccount may get and list pods and pods/log in the demo namespace
- The ServiceAccount may get and list deployments in the demo namespace
- The ServiceAccount may not get secrets, create pods or delete deployments in demo
- The Role grants nothing outside demo, so getting pods in kube-system is denied
- auth can-i --list shows the pods and deployments grants and no secrets grant
- A delete attempt as the ServiceAccount is refused by the API server and the Deployment is unchanged

It holds no program of its own: `steps.py`, the same file in every such test, runs the `kubectl` commands of `steps.json`. The control plane is real. The nodes and pods are emulated, so nothing runs inside a pod.

Run it with `python3 steps.py`. It takes about 1 minute.
