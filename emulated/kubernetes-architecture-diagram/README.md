# Which part of Kubernetes does what

The repair in the article, and two of its "one part stops" rows, as `kubectl` commands in `steps.json`: a deleted pod is replaced,
gets a node and joins the address list. Without the scheduler the new pod stays Pending. Without the controller manager there
is no new pod, and the old address stays in the list.

**Not** tested: the request path, kube-proxy, the kubelet and CoreDNS, because the nodes and pods are emulated, and the times.
