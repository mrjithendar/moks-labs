# A Kubernetes troubleshooting chart's checks: refused pods, Pending pods and hidden broken rollouts, on an emulated Kubernetes

**18 checks passed** in run 1.

| | |
| --- | --- |
| Article | [Kubernetes troubleshooting flowchart: from symptom to verified fix](https://jithendar.com/blog/kubernetes-troubleshooting-flowchart) |
| Test | [its files, as they ran](https://github.com/mrjithendar/moks-labs/tree/1161be6272f3/emulated/kubernetes-troubleshooting-flowchart) |
| Finished | 2026-12-31 04:12:56 UTC |
| Ran on | Ubuntu 24.04 |
| Took | 36.0 s |
| Tools | python3 3.12.3 |

## Command and output

```text
$ python3 steps.py
Downloaded for this run, each against a fixed SHA-256, and removed at its end: etcd, kube-apiserver, kube-controller-manager, kube-scheduler, kwok, stages.yaml.
Kubernetes v1.37.4: an API server and its store on this machine, without nodes or containers.
Emulated nodes (KWOK v0.8.0): worker-1, worker-2. The control plane is real; nothing runs inside a pod.
        $ kubectl apply -f web.yaml
        | namespace/shop created
        | deployment.apps/web created
        | Warning: would violate PodSecurity "restricted:latest": allowPrivilegeEscalation != false (container "nginx" must set securityContext.allowPrivilegeEscalation=false), unr ...
        create the shop namespace with restricted Pod Security and a Deployment whose pod template violates it
        $ kubectl get pods -n shop -l app=web
        | No resources found in shop namespace.
ok      article  the refused Deployment creates no pod at all, so no new row appears
        $ kubectl get events -n shop --field-selector reason=FailedCreate -o custom-columns=MSG:.message
        | MSG
        | Error creating: pods "<pod>" is forbidden: violates PodSecurity "restricted:latest": allowPrivilegeEscalation != false (container "nginx" must set security ...
        | Error creating: pods "<pod>" is forbidden: violates PodSecurity "restricted:latest": allowPrivilegeEscalation != false (container "nginx" must set security ...
        | Error creating: pods "<pod>" is forbidden: violates PodSecurity "restricted:latest": allowPrivilegeEscalation != false (container "nginx" must set security ...
        | Error creating: pods "<pod>" is forbidden: violates PodSecurity "restricted:latest": allowPrivilegeEscalation != false (container "nginx" must set security ...
        | Error creating: pods "<pod>" is forbidden: violates PodSecurity "restricted:latest": allowPrivilegeEscalation != false (container "nginx" must set security ...
        | Error creating: pods "<pod>" is forbidden: violates PodSecurity "restricted:latest": allowPrivilegeEscalation != false (container "nginx" must set security ...
ok      article  the refusal is recorded as a FailedCreate event that names Pod Security, not on any pod
        $ kubectl apply -f web-fixed.yaml
        | deployment.apps/web configured
        repair: apply a pod template that meets restricted
        $ kubectl get deploy web -n shop -o 'jsonpath={.status.readyReplicas}/{.status.updatedReplicas}'
        | 1/1
ok      article  after the repair the pod appears and the Deployment is fully ready and up to date
        $ kubectl apply -f quota.yaml
        | resourcequota/pod-quota created
        set a quota of one pod in the namespace
        $ kubectl scale deploy web -n shop --replicas=2
        | deployment.apps/web scaled
        scale the Deployment to two replicas
        $ kubectl get pods -n shop -l app=web -o 'jsonpath={.items[*].status.phase}'
        | Running
ok      article  the quota keeps the second pod from being created, so only one pod runs
        $ kubectl get events -n shop --field-selector reason=FailedCreate -o custom-columns=MSG:.message
        | MSG
        | Error creating: pods "<pod>" is forbidden: violates PodSecurity "restricted:latest": allowPrivilegeEscalation != false (container "nginx" must set security ...
        | Error creating: pods "<pod>" is forbidden: violates PodSecurity "restricted:latest": allowPrivilegeEscalation != false (container "nginx" must set security ...
        | Error creating: pods "<pod>" is forbidden: violates PodSecurity "restricted:latest": allowPrivilegeEscalation != false (container "nginx" must set security ...
        | Error creating: pods "<pod>" is forbidden: violates PodSecurity "restricted:latest": allowPrivilegeEscalation != false (container "nginx" must set security ...
        | Error creating: pods "<pod>" is forbidden: violates PodSecurity "restricted:latest": allowPrivilegeEscalation != false (container "nginx" must set security ...
        | Error creating: pods "<pod>" is forbidden: violates PodSecurity "restricted:latest": allowPrivilegeEscalation != false (container "nginx" must set security ...
        | Error creating: pods "<pod>" is forbidden: violates PodSecurity "restricted:latest": allowPrivilegeEscalation != false (container "nginx" must set security ...
        | Error creating: pods "<pod>" is forbidden: violates PodSecurity "restricted:latest": allowPrivilegeEscalation != false (container "nginx" must set security ...
        | Error creating: pods "<pod>" is forbidden: violates PodSecurity "restricted:latest": allowPrivilegeEscalation != false (container "nginx" must set security ...
        | Error creating: pods "<pod>" is forbidden: exceeded quota: pod-quota, requested: pods=1, used: pods=1, limited: pods=1
        | Error creating: pods "<pod>" is forbidden: exceeded quota: pod-quota, requested: pods=1, used: pods=1, limited: pods=1
        | Error creating: pods "<pod>" is forbidden: exceeded quota: pod-quota, requested: pods=1, used: pods=1, limited: pods=1
        | Error creating: pods "<pod>" is forbidden: exceeded quota: pod-quota, requested: pods=1, used: pods=1, limited: pods=1
        | ... 2 more lines
ok      article  the quota refusal is recorded as a FailedCreate event that says exceeded quota
        $ kubectl delete resourcequota pod-quota -n shop
        | resourcequota "pod-quota" deleted from shop namespace
        repair: lift the quota
        $ kubectl get pods -n shop -l app=web -o 'jsonpath={.items[*].status.phase}'
        | Running Running
ok      article  the missing pod appears without another rollout and both pods run
        $ kubectl get deploy web -n shop -o 'jsonpath={.status.readyReplicas}'
        | 2
ok      article  both pods are ready
        $ kubectl apply -f big.yaml
        | deployment.apps/big created
        | deployment.apps/pick created
        create a Deployment whose CPU request fits no node and one whose node affinity matches no node
        $ kubectl g
…
```

The test covers what its output lists. Addresses and names of machines are left out of the output.
