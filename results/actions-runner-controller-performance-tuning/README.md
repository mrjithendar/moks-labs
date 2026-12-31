# ARC tuning claims about scheduler behavior, image pull policy defaults, pod priority and topology spread, on an emulated Kubernetes

**16 checks passed** in run 1.

| | |
| --- | --- |
| Article | [Actions Runner Controller Performance Tuning for Scale Sets](https://jithendar.com/blog/actions-runner-controller-performance-tuning) |
| Test | [its files, as they ran](https://github.com/mrjithendar/moks-labs/tree/e7f8fd58b2db/emulated/actions-runner-controller-performance-tuning) |
| Finished | 2026-12-31 04:18:17 UTC |
| Ran on | Ubuntu 24.04 |
| Took | 54.0 s |
| Tools | python3 3.12.3 |

## Command and output

```text
$ python3 steps.py
Downloaded for this run, each against a fixed SHA-256, and removed at its end: etcd, kube-apiserver, kube-controller-manager, kube-scheduler, kwok, stages.yaml.
Kubernetes v1.37.4: an API server and its store on this machine, without nodes or containers.
Emulated nodes (KWOK v0.8.0): worker-1, worker-2, worker-3. The control plane is real; nothing runs inside a pod.
        $ kubectl apply -f pullpods.yaml
        | namespace/runners created
        | pod/pull-fixed created
        | pod/pull-latest created
        | pod/pull-untagged created
        create the runners namespace and three pods with different image tags
        $ kubectl get pod pull-fixed -n runners -o 'jsonpath={.spec.containers[0].imagePullPolicy}'
        | IfNotPresent
ok      article  a container with a fixed image tag gets imagePullPolicy IfNotPresent
        $ kubectl get pod pull-latest -n runners -o 'jsonpath={.spec.containers[0].imagePullPolicy}'
        | Always
ok      article  a container with the :latest tag gets imagePullPolicy Always
        $ kubectl get pod pull-untagged -n runners -o 'jsonpath={.spec.containers[0].imagePullPolicy}'
        | Always
ok      article  a container with no tag gets imagePullPolicy Always
        $ kubectl apply -f requests.yaml
        | pod/runner-dind-sum created
        | pod/runner-dind-fits created
        | pod/runner-init-large created
        create the sidecar and init container pods
        $ kubectl get pod runner-dind-sum -n runners -o 'jsonpath={.status.phase}'
        | Pending
ok      article  the scheduler sees a sidecar's request added to the app container's: 1 CPU plus 1.5 CPU does not fit a 2-CPU node, so the pod stays Pending
        $ kubectl get events -n runners --field-selector involvedObject.name=runner-dind-sum,reason=FailedScheduling -o custom-columns=TEXT:.message
        | TEXT
        | 0/3 nodes are available: 3 Insufficient cpu. preemption: 0/3 nodes are available: 3 Preemption is not helpful for scheduling.
ok      article  the FailedScheduling event names Insufficient cpu
        $ kubectl get pod runner-dind-fits -n runners -o 'jsonpath={.status.phase}'
        | Running
ok      article  when the sidecar and container requests summed fit a node, the pod is placed
        $ kubectl get pod runner-init-large -n runners -o 'jsonpath={.status.phase}'
        | Running
ok      article  a plain init container's larger request is used on its own and not added to the app container's: a 2-CPU init container with a 1.5-CPU app container still fits a 2-CPU node
        $ kubectl delete -f requests.yaml
        | pod "runner-dind-sum" deleted from runners namespace
        | pod "runner-dind-fits" deleted from runners namespace
        | pod "runner-init-large" deleted from runners namespace
        remove the request pods
        $ kubectl apply -f priority-a.yaml
        | priorityclass.scheduling.k8s.io/ci-low created
        | pod/filler-1 created
        | pod/filler-2 created
        | pod/filler-3 created
        create the priority class and three 2-CPU filler pods
        $ kubectl get pod filler-1 -n runners -o 'jsonpath={.status.phase}'
        | Running
        filler-1 takes a whole node
        $ kubectl get pod filler-2 -n runners -o 'jsonpath={.status.phase}'
        | Running
        filler-2 takes a whole node
        $ kubectl get pod filler-3 -n runners -o 'jsonpath={.status.phase}'
        | Running
        filler-3 takes a whole node
        $ kubectl apply -f priority-b.yaml
        | pod/app-wait created
        | pod/ci-wait created
        create the application pod without a priority class and the runner pod with the negative one
        $ kubectl get pod app-wait -n runners -o 'jsonpath={.spec.priority}'
        | 0
ok      article  a pod without a priority class has priority 0
        $ kubectl get pod ci-wait -n runners -o 'jsonpath={.spec.priority}'
        | -10
ok      article  a pod with the ci-low class of value -10 has priority -10
        $ kubectl get pod app-wait -n runners -o 'jsonpath={.status.phase}'
        | Pending
        the application pod is Pending with all nodes full
        $ kubectl get pod ci-wait -n runners -o 'jsonpath={.status.phase}'
        | Pending
        the negative-priority runner pod is Pending with all nodes full
        $ kubectl delete pod filler-1 -n runners
        | pod "filler-1" deleted from runners namespace
        free one node
        $ kubectl get pod app-wait -n runners -o 'jsonpath={.status.phase}'
        | Running
ok      article  the scheduler places the priority-0 application pod on the freed node
        $ kubectl get pod ci-wait -n runners -o 'jsonpath={.status.phase}'
        | Pending
ok      article  the negative-priority runner pod stays Pending after the application pod took the node
        $ kubectl delete pods -n runners --all
        | pod "app-wait" deleted from runners namespace
        | pod "ci-wait" deleted from runners namespace
        | pod "filler-2" deleted from runners namespace
        | pod "filler-3" deleted from runners namespace
        | pod "pull-fixed" deleted from runners namespace
        | pod "pull-latest" deleted from runners namespace
        | pod "pull-untagged" deleted from runners namespace
        remove all pods so the nodes are free
        $ kubectl apply -f spread.yaml
        | pod/ci-job-1 created
        | pod/ci-job-2 created
        | pod/ci-job-3 created
        | pod/ci-job-4 created
        | pod/ci-job-5 created
        | pod/ci-job-6 created
        | pod/ci-job-7 created
        create the runner pods with the article's topology spread constraint: six pinned two per node and a seventh pinned to worker-1
        $ kubectl get pods -n runners --field-selector spec.nodeName=worker-1 -o 'jsonpath={.items[*].metadata.name}'
        | ci-job-1 ci-job-2
ok      open     worker-1 holds exactly the first two runner pods
        $ kubectl get pods -n runners --field-selector spec.nodeName=worker-2 -o 'jsonpath={.items[*].m
…
```

The test covers what its output lists. Addresses and names of machines are left out of the output.
