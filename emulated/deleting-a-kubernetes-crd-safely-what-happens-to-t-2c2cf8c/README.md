# CRD deletion, finalizers and propagation policies, on an emulated Kubernetes

Compares the commands and code of one article with what it says about them:

- A CRD installs a REST API endpoint for its custom resource
- A CRD name that is not <plural>.<group> is rejected
- A CRD is a single non-namespaced object
- Deleting a namespace removes its custom objects but not the CRD
- An unqualified finalizer name is accepted on a custom object, with a warning
- Deleting an object with a finalizer sets deletionTimestamp and leaves it terminating
- Removing the finalizer completes the deletion
- Foreground deletion sets the foregroundDeletion finalizer and the owner stays visible until its dependents are gone
- The default cascade is background, which deletes the dependents too
- Orphan deletion leaves the dependents (the ReplicaSet) running
- Deleting a CRD waits while one of its objects still has a finalizer: the command has not returned after 120 seconds, the endpoint is still listed and the object can still be read
- Applying the same CRD again does not cancel its deletion
- Once that finalizer is removed, the CRD and its REST API endpoint go too
- Recreating the same CRD starts out empty

It holds no program of its own: `steps.py`, the same file in every such test, runs the `kubectl` commands of `steps.json`. The control plane is real. The nodes and pods are emulated, so nothing runs inside a pod.

Run it with `python3 steps.py`. It takes about 5 minutes.

## Changes

- 2027-01-01: the first version expected the API server to reject the finalizer `bad`. It accepts that name on a custom object and only warns, so the object kept a finalizer that nothing removes, and the CRD's deletion waited for it. The test now expects that, and removes the finalizer by hand afterwards.
- 2027-01-01: the controller manager is stopped while the foreground deletion is read. On a fast machine the Deployment was gone before the next command could look at it.
