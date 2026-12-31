# Pod QoS classes, limits used as requests, and scheduling from declared requests, on an emulated Kubernetes

Compares the commands and code of one article with what it says about them:

- A Pod whose only container has CPU and memory requests equal to its limits, all above zero, is QoS class Guaranteed
- When only a CPU limit is set and the request is left empty, Kubernetes uses the limit as the request
- When only a memory limit is set and the request is left empty, Kubernetes uses the limit as the request
- A Pod with a CPU request set but without equal requests and limits is QoS class Burstable
- A Pod whose only container sets no request and no limit is QoS class BestEffort
- kubectl get pods -o custom-columns=NAME:.metadata.name,QOS:.status.qosClass prints one row per Pod with the class in the second column
- The scheduler turns a Pod away when the declared requests already placed leave no room, even though the nodes are idle
- The scheduling failure is reported as Insufficient cpu and the Pod stays Pending

It holds no program of its own: `steps.py`, the same file in every such test, runs the `kubectl` commands of `steps.json`. The control plane is real. The nodes and pods are emulated, so nothing runs inside a pod.

Run it with `python3 steps.py`. It takes about 2 minutes.
