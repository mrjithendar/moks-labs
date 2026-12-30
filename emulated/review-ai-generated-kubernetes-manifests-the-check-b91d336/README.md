# Server-side dry run, strict field validation and Pod Security admission for generated manifests, on an emulated Kubernetes

Compares the commands and code of one article with what it says about them:

- kubectl apply validates strictly by default and rejects a container-level field placed at pod level with a strict decoding error
- kubectl apply --dry-run=server sends the request to the API server and persists nothing
- a server-side dry run returns defaulted fields
- a dry run does not give the uid that the real object gets
- the schema accepts privileged: true, so only policy refuses it
- Pod Security Admission runs during a server-side dry run and refuses a privileged pod in a baseline namespace
- Pod Security Admission cannot refuse a :latest image tag
- a warn-mode Pod Security label produces a warning on a dry run without blocking it
- client dry run only prints the object that would be sent

It holds no program of its own: `steps.py`, the same file in every such test, runs the `kubectl` commands of `steps.json`. The control plane is real. The nodes and pods are emulated, so nothing runs inside a pod.

Run it with `python3 steps.py`. It takes about 3 minutes.
