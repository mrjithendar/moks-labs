# Which part of Kubernetes does what: a deleted pod, a stopped scheduler and a stopped controller manager, on an emulated Kubernetes

**10 checks passed** in run 1.

| | |
| --- | --- |
| Article | [Kubernetes architecture diagram: one request and one repair, traced](https://jithendar.com/blog/kubernetes-architecture-diagram) |
| Test | [its files, as they ran](https://github.com/mrjithendar/moks-labs/tree/65b68eff2547/emulated/kubernetes-architecture-diagram) |
| Finished | 2026-12-26 18:45:51 UTC |
| Ran on | Ubuntu 24.04 |
| Took | 82.0 s |
| Tools | python3 3.12.3 |

## Command and output

```text
$ python3 steps.py
Downloaded for this run, each against a fixed SHA-256, and removed at its end: etcd, kube-apiserver, kube-controller-manager, kube-scheduler, kwok, stages.yaml.
Kubernetes v1.37.4: an API server and its store on this machine, without nodes or containers.
Emulated nodes (KWOK v0.8.0): worker-1, worker-2. The control plane is real; nothing runs inside a pod.
        $ kubectl apply -f web.yaml
        | deployment.apps/web created
        | service/web created
        The article's web.yaml: a Deployment of two pods and its Service.
        $ kubectl rollout status deployment/web --timeout=60s
        | Waiting for deployment "web" rollout to finish: 0 of 2 updated replicas are available...
        | Waiting for deployment "web" rollout to finish: 1 of 2 updated replicas are available...
        | deployment "web" successfully rolled out
        Both pods are ready.
        $ kubectl get endpointslices -l kubernetes.io/service-name=web -o 'jsonpath={.items[*].endpoints[*].conditions.ready}'
        | true true
ok      article  the address list of the Service has two ready addresses
        $ kubectl get events -o custom-columns=FROM:.reportingComponent,REASON:.reason,OBJECT:.involvedObject.name
        | FROM                    REASON                   OBJECT
        | default-scheduler       Scheduled                <pod>
        | default-scheduler       Scheduled                <pod>
        | replicaset-controller   SuccessfulCreate         web-557b549b96
        | replicaset-controller   SuccessfulCreate         web-557b549b96
        | deployment-controller   ScalingReplicaSet        web
        | endpoint-controller     FailedToCreateEndpoint   web
        | node-controller         RegisteredNode           worker-1
        | node-controller         RegisteredNode           worker-2
ok      article  events: replicaset-controller reports SuccessfulCreate, default-scheduler reports Scheduled
        $ kubectl get pods -l app=web -o 'jsonpath={.items[0].metadata.name}'
        | <pod>
        The pod to delete.
        $ kubectl get pods -l app=web -o 'jsonpath={.items[*].metadata.name}'
        | <pod> <pod>
        Both pods before the repair.
        $ kubectl delete pod <pod> --wait=false
        | pod "<pod>" deleted from default namespace
        The repair, step A: one pod is deleted.
        $ kubectl get pods -l app=web -o 'jsonpath={.items[*].metadata.name}'
        | <pod> <pod>
ok      article  step C: the ReplicaSet controller creates a new pod
        $ kubectl get deployment web -o 'jsonpath={.status.readyReplicas}'
        | 2
ok      article  step D: the scheduler gives it a node, and two pods are ready again
        $ kubectl get endpointslices -l kubernetes.io/service-name=web -o 'jsonpath={.items[*].endpoints[*].targetRef.name} {.items[*].endpoints[*].conditions.ready}'
        | <pod> <pod> true true
ok      article  step G: the address list shows the new pod ready, and no longer the old one
        The scheduler is stopped.
        $ kubectl get pods -l app=web -o 'jsonpath={.items[0].metadata.name}'
        | <pod>
        The pod to delete.
        $ kubectl delete pod <pod> --wait=false
        | pod "<pod>" deleted from default namespace
        One pod is deleted, without a scheduler.
        $ kubectl get pods -l app=web --no-headers --field-selector status.phase=Pending -o custom-columns=PHASE:.status.phase,NODE:.spec.nodeName
        | Pending   <none>
ok      article  without the scheduler a new pod appears and stays Pending, with no node
        The scheduler is started again.
        $ kubectl get endpointslices -l kubernetes.io/service-name=web -o 'jsonpath={.items[*].endpoints[*].conditions.ready}'
        | true true
ok      open     with the scheduler back, the waiting pod gets a node and is ready
        $ kubectl get pods -l app=web -o 'jsonpath={.items[0].metadata.name}'
        | <pod>
        The pod to delete.
        $ kubectl get endpointslices -l kubernetes.io/service-name=web -o 'jsonpath={.items[*].endpoints[*].targetRef.name} {.items[*].endpoints[*].conditions.ready}'
        | <pod> <pod> true true
        The address list before the next fault.
        The controller manager is stopped.
        $ kubectl delete pod <pod> --wait=false
        | pod "<pod>" deleted from default namespace
        One pod is deleted, without a controller manager.
        $ kubectl get pods -l app=web -o 'jsonpath={.items[*].status.phase}'
        | Running
ok      article  without the controller manager there is no new pod: one of two is left
        $ kubectl get endpointslices -l kubernetes.io/service-name=web -o 'jsonpath={.items[*].endpoints[*].targetRef.name} {.items[*].endpoints[*].conditions.ready}'
        | <pod> <pod> true true
ok      article  and the deleted pod's address stays in the list
        The controller manager is started again.
        $ kubectl get endpointslices -l kubernetes.io/service-name=web -o 'jsonpath={.items[*].endpoints[*].targetRef.name} {.items[*].endpoints[*].conditions.ready}'
        | <pod> <pod> true true
ok      open     with the controller manager back, the list is right again: two ready pods, without the deleted one

Not tested: anything inside a container, and what the kubelet, the network and storage do. The nodes and pods only play their part.
Every check is as expected.
```

The test covers what its output lists. Addresses and names of machines are left out of the output.
