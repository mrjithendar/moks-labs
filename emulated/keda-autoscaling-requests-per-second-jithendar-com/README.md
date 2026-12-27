# Removing replicas from a Deployment: client-side apply drops to one pod, set-last-applied prevents it, on an emulated Kubernetes

Compares the commands and code of one article with what it says about them:

- A Deployment applied with replicas: 2 and then re-applied without a replicas field falls back to one pod
- kubectl apply set-last-applied rewrites the last-applied annotation from the new manifest so it no longer contains replicas
- After set-last-applied, applying the manifest without replicas leaves the Deployment at its existing 2 replicas

It holds no program of its own: `steps.py`, the same file in every such test, runs the `kubectl` commands of `steps.json`. The control plane is real. The nodes and pods are emulated, so nothing runs inside a pod.

Run it with `python3 steps.py`. It takes about 3 minutes.
