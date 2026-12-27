# Scheduler counts memory requests, overcommitted limits are allowed, and rollouts surge a new pod first, on an emulated Kubernetes

Compares the commands and code of one article with what it says about them:

- The scheduler adds up memory requests, so pods whose limits add up to far more than the node still get placed
- A pod whose memory request does not fit stays Pending with an Insufficient memory scheduling event
- A Deployment's default rolling update allows a surge, so a new pod starts while the old ready pod is still kept

It holds no program of its own: `steps.py`, the same file in every such test, runs the `kubectl` commands of `steps.json`. The control plane is real. The nodes and pods are emulated, so nothing runs inside a pod.

Run it with `python3 steps.py`. It takes about 3 minutes.
