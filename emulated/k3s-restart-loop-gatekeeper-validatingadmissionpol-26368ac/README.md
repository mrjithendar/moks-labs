# A failurePolicy Fail ValidatingAdmissionPolicy with a CRD paramKind denies every write when the CRD is gone, on an emulated Kubernetes

Compares the commands and code of one article with what it says about them:

- While the paramKind's custom resource type exists, the policy refuses a Pod with a hostPath volume with its own message and allows a Pod without one
- With the paramKind's custom resource definition deleted, the policy fails to configure and refuses a matched write, naming the policy and the paramKind it cannot find
- Cluster-scoped objects match the policy although its only narrowing is a namespaceSelector: labelling a Node is denied
- Creating another CustomResourceDefinition is denied the same way
- A Pod admitted before the CRD was removed keeps running while every write is refused

It holds no program of its own: `steps.py`, the same file in every such test, runs the `kubectl` commands of `steps.json`. The control plane is real. The nodes and pods are emulated, so nothing runs inside a pod.

Run it with `python3 steps.py`. It takes about 2 minutes.
