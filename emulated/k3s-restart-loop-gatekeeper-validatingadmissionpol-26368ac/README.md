# A failurePolicy Fail ValidatingAdmissionPolicy with a CRD paramKind denies every write when the CRD is gone, on an emulated Kubernetes

Compares the commands and code of one article with what it says about them:

- A ValidatingAdmissionPolicy with failurePolicy Fail whose paramKind points at a custom resource refuses a matched write while that resource type is gone, naming the policy and the paramKind it cannot find.
- Cluster-scoped objects match such a policy although its only narrowing is a namespaceSelector: labelling a Node is denied.
- Creating a CustomResourceDefinition is denied the same way.
- While the paramKind's custom resource exists, the same policy evaluates normally and refuses a Pod with a hostPath volume with its own message.
- The same policy allows a Pod without a hostPath volume.
- A Pod admitted before the CRD was removed keeps running while every write is refused.

It holds no program of its own: `steps.py`, the same file in every such test, runs the `kubectl` commands of `steps.json`. The control plane is real. The nodes and pods are emulated, so nothing runs inside a pod.

Run it with `python3 steps.py`. It takes about 2 minutes.
