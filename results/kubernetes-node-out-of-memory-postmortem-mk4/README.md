# Scheduler counts memory requests, overcommitted limits are allowed, and rollouts surge a new pod first, on an emulated Kubernetes

**4 checks passed** in run 1.

| | |
| --- | --- |
| Article | [Postmortem: My kubectl rollout restart Ran a Kubernetes Node Out of Memory](https://jithendar.com/blog/kubernetes-node-out-of-memory-postmortem-mk4) |
| Test | [its files, as they ran](https://github.com/mrjithendar/moks-labs/tree/9bcaa77e4085/emulated/kubernetes-node-out-of-memory-postmortem-mk4) |
| Finished | 2026-12-27 05:59:42 UTC |
| Ran on | Ubuntu 24.04 |
| Took | 27.0 s |
| Tools | python3 3.12.3 |

## Command and output

```text
$ python3 steps.py
Downloaded for this run, each against a fixed SHA-256, and removed at its end: etcd, kube-apiserver, kube-controller-manager, kube-scheduler, kwok, stages.yaml.
Kubernetes v1.37.4: an API server and its store on this machine, without nodes or containers.
Emulated nodes (KWOK v0.8.0): worker-1, worker-2. The control plane is real; nothing runs inside a pod.
        $ kubectl apply -f a.yaml
        | deployment.apps/overcommit created
        prepare: six pods that request 1Gi each but have 3Gi limits
        $ kubectl get deployment overcommit -o 'jsonpath={.status.readyReplicas}'
        | 6
ok      article  the scheduler places all six pods: it counts requests (6Gi), not limits (18Gi, far more than the 8Gi of the nodes)
        $ kubectl apply -f b.yaml
        | deployment.apps/toobig created
        prepare: one pod whose request of 2Gi no longer fits on any node
        $ kubectl get events -o custom-columns=REASON:.reason,TEXT:.message
        | REASON              TEXT
        | Scheduled           Successfully assigned default/<pod> to worker-2
        | Scheduled           Successfully assigned default/<pod> to worker-1
        | Scheduled           Successfully assigned default/<pod> to worker-2
        | Scheduled           Successfully assigned default/<pod> to worker-2
        | Scheduled           Successfully assigned default/<pod> to worker-1
        | Scheduled           Successfully assigned default/<pod> to worker-1
        | SuccessfulCreate    Created pod: <pod>
        | SuccessfulCreate    Created pod: <pod>
        | SuccessfulCreate    Created pod: <pod>
        | SuccessfulCreate    Created pod: <pod>
        | SuccessfulCreate    Created pod: <pod>
        | SuccessfulCreate    Created pod: <pod>
        | ScalingReplicaSet   Scaled up replica set overcommit-58586685b from 0 to 6
        | ... 3 more lines
ok      article  the pod that does not fit by requests stays Pending with Insufficient memory
        $ kubectl apply -f surge.yaml
        | deployment.apps/surge created
        prepare: a one-replica deployment that becomes ready
        $ kubectl wait --for=condition=available deployment/surge --timeout=60s
        | deployment.apps/surge condition met
        the deployment becomes available
        $ kubectl get deployment surge -o 'jsonpath={.spec.strategy.rollingUpdate.maxSurge} {.spec.strategy.rollingUpdate.maxUnavailable}'
        | 25% 25%
ok      article  the default rolling update strategy allows a surge of 25% and 25% unavailable
        $ kubectl rollout restart deployment/surge
        | deployment.apps/surge restarted
        rollout restart works on the healthy deployment
        $ kubectl rollout status deployment/surge --timeout=60s
        | Waiting for deployment "surge" rollout to finish: 1 old replicas are pending termination...
        | Waiting for deployment "surge" rollout to finish: 1 old replicas are pending termination...
        | deployment "surge" successfully rolled out
        the restart finishes
        $ kubectl patch deployment surge --type=merge -p '{"spec":{"template":{"metadata":{"annotations":{"lab.example.com/outcome":"never-ready"}}}}}'
        | deployment.apps/surge patched
        prepare: change the template so the next new pod never becomes ready (stands in for a restart whose new pod is slow)
        $ kubectl get deployment surge -o 'jsonpath={.status.replicas} {.status.readyReplicas}'
        | 2 1
ok      article  a rollout starts the new pod before stopping the old one: two pods exist, only one ready

Not tested: anything inside a container, and what the kubelet, the network and storage do. The nodes and pods only play their part.
Every check is as expected.
```

The test covers what its output lists. Addresses and names of machines are left out of the output.
