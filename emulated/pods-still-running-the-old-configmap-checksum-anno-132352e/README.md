# Checksum annotation change rolls a Deployment; a ConfigMap-only change does not, on an emulated Kubernetes

Compares the commands and code of one article with what it says about them:

- An envFrom configMapRef entry in the Deployment marks the pods as env-var consumers of the ConfigMap
- Applying a changed checksum annotation in the pod template makes the Deployment roll out new pods
- kubectl rollout status deployment/web reports the rollout succeeded
- After the rollout the pod names differ from the previous generation, so the pods were replaced
- The new pods carry the new checksum annotation value, different from the old one
- Changing only the ConfigMap data leaves the running pods in place, nothing rolls
- An immutable ConfigMap cannot be mutated, the API server refuses the update

It holds no program of its own: `steps.py`, the same file in every such test, runs the `kubectl` commands of `steps.json`. The control plane is real. The nodes and pods are emulated, so nothing runs inside a pod.

Run it with `python3 steps.py`. It takes about 3 minutes.
