# Group-prefix RBAC mapping and the impersonation can-i check for OIDC groups, on an emulated Kubernetes

Compares the commands and code of one article with what it says about them:

- A user impersonated with the group oidc:engineering, which a ClusterRoleBinding binds to the view role, may list pods in the default namespace (kubectl auth can-i --as=alice --as-group=oidc:engineering answers yes)
- The view ClusterRole lets that group list pods but not delete them
- The user alice alone, impersonated without any group, is denied
- A binding that names the unprefixed group engineering does not grant the prefixed token group oidc:engineering: the user authenticates but is denied everything
- The mistaken binding still grants the plain group name engineering

It holds no program of its own: `steps.py`, the same file in every such test, runs the `kubectl` commands of `steps.json`. The control plane is real. The nodes and pods are emulated, so nothing runs inside a pod.

Run it with `python3 steps.py`. It takes about 2 minutes.
