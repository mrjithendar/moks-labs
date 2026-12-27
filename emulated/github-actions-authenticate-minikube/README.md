# CI ServiceAccount Role: kubectl auth can-i answers for a narrow namespaced Role, on an emulated Kubernetes

Compares the commands and code of one article with what it says about them:

- The Role lets the ServiceAccount patch the four named Deployments, such as jithendar-com
- patch is limited by resourceNames, so another Deployment such as moks-portal is refused
- The ServiceAccount cannot read Secrets, create pods or delete Deployments
- The Role is namespaced, so it grants nothing in kube-system
- The Role allows reading pods and Deployments for rollout status
- A Secret of type kubernetes.io/service-account-token with the service-account.name annotation is accepted and stored

It holds no program of its own: `steps.py`, the same file in every such test, runs the `kubectl` commands of `steps.json`. The control plane is real. The nodes and pods are emulated, so nothing runs inside a pod.

Run it with `python3 steps.py`. It takes about 3 minutes.
