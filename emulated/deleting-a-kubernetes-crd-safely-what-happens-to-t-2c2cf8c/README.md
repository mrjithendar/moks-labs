# CRD deletion, finalizers and propagation policies, on an emulated Kubernetes

Compares the commands and code of one article with what it says about them:

- A CRD installs a REST API endpoint for its custom resource
- A CRD name that is not <plural>.<group> is rejected
- A CRD is a single non-namespaced object
- Deleting a namespace removes its custom objects but not the CRD
- An unqualified finalizer name is rejected by the API server
- Deleting an object with a finalizer sets deletionTimestamp and leaves it terminating
- Removing the finalizer completes the deletion
- Foreground deletion sets the foregroundDeletion finalizer and the owner stays visible until its dependents are gone
- The default cascade is background, which deletes the dependents too
- Orphan deletion leaves the dependents (the ReplicaSet) running
- Deleting a CRD uninstalls the REST API endpoint and removes every custom object
- Recreating the same CRD starts out empty

It holds no program of its own: `steps.py`, the same file in every such test, runs the `kubectl` commands of `steps.json`. The control plane is real. The nodes and pods are emulated, so nothing runs inside a pod.

Run it with `python3 steps.py`. It takes about 4 minutes.
