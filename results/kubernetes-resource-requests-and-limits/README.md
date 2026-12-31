# Pod QoS classes, limits used as requests, and scheduling from declared requests, on an emulated Kubernetes

**8 checks passed** in run 1.

| | |
| --- | --- |
| Article | [Kubernetes Resource Requests and Limits: Throttling, OOM Kills, QoS](https://jithendar.com/blog/kubernetes-resource-requests-and-limits) |
| Test | [its files, as they ran](https://github.com/mrjithendar/moks-labs/tree/ac87a26d6cc7/emulated/kubernetes-resource-requests-and-limits) |
| Finished | 2026-12-31 16:56:19 UTC |
| Ran on | Ubuntu 24.04 |
| Took | 52.0 s |
| Tools | python3 3.12.3 |

## Command and output

```text
$ python3 steps.py
Downloaded for this run, each against a fixed SHA-256, and removed at its end: etcd, kube-apiserver, kube-controller-manager, kube-scheduler, kwok, stages.yaml.
Kubernetes v1.37.4: an API server and its store on this machine, without nodes or containers.
Emulated nodes (KWOK v0.8.0): worker-1, worker-2. The control plane is real; nothing runs inside a pod.
        $ kubectl apply -f guaranteed.yaml
        | pod/guaranteed-example created
        the article's example Pod manifest is applied
        $ kubectl get pod guaranteed-example -o 'jsonpath={.status.qosClass}'
        | Guaranteed
ok      article  a Pod whose only container has CPU and memory requests equal to its limits, all above zero, is QoS class Guaranteed
        $ kubectl apply -f limits-only.yaml
        | pod/limits-only created
        a Pod with only limits set is applied
        $ kubectl get pod limits-only -o 'jsonpath={.spec.containers[0].resources.requests.cpu}'
        | 500m
ok      article  when only a CPU limit is set and the request is left empty, Kubernetes uses the limit as the request
        $ kubectl get pod limits-only -o 'jsonpath={.spec.containers[0].resources.requests.memory}'
        | 256Mi
ok      article  when only a memory limit is set and the request is left empty, Kubernetes uses the limit as the request
        $ kubectl apply -f others.yaml
        | pod/burstable-example created
        | pod/besteffort-example created
        | pod/fill-a created
        | pod/fill-b created
        pods for the Burstable, BestEffort and capacity cases are applied
        $ kubectl get pod burstable-example -o 'jsonpath={.status.qosClass}'
        | Burstable
ok      article  a Pod with a CPU request set but without equal requests and limits is QoS class Burstable
        $ kubectl get pod besteffort-example -o 'jsonpath={.status.qosClass}'
        | BestEffort
ok      article  a Pod whose only container sets no request and no limit is QoS class BestEffort
        $ kubectl get pods -o custom-columns=NAME:.metadata.name,QOS:.status.qosClass
        | NAME                 QOS
        | besteffort-example   BestEffort
        | burstable-example    Burstable
        | fill-a               Burstable
        | fill-b               Burstable
        | guaranteed-example   Guaranteed
        | limits-only          Guaranteed
ok      article  the custom-columns command prints one row per Pod with the QoS class in the second column
        $ kubectl wait --for=condition=PodScheduled pod/fill-a pod/fill-b --timeout=60s
        | pod/fill-a condition met
        | pod/fill-b condition met
        both 1000m fill pods are placed before the last Pod is applied
        $ kubectl apply -f pending.yaml
        | pod/leftover created
        a Pod whose CPU request does not fit next to the declared requests already placed is applied
        $ kubectl get pod leftover -o 'jsonpath={.status.phase}'
        | Pending
ok      article  the scheduler turns the Pod away even though the nodes are idle, because the capacity check sums declared requests, so the Pod stays Pending
        $ kubectl describe pod leftover
        | Name:         leftover
        | Namespace:    default
        | Priority:     0
        | Node:         <none>
        | Labels:       <none>
        | Annotations:  <none>
        | Status:       Pending
        | IP:           
        | IPs:          <none>
        | Containers:
        |   app:
        |     Image:      registry.example.com/app:1.0.0
        |     Port:       <none>
        |     Host Port:  <none>
        | ... 16 more lines
ok      article  the scheduling failure is reported as insufficient cpu

Not tested: anything inside a container, and what the kubelet, the network and storage do. The nodes and pods only play their part.
Every check is as expected.
```

The test covers what its output lists. Addresses and names of machines are left out of the output.
