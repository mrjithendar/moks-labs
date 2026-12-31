# Required topology spread for two replicas and the seo-flow CronJob spec, on an emulated Kubernetes

**4 checks passed** in run 2.

| | |
| --- | --- |
| Article | [How I Built jithendar.com: CrewAI Pipelines, Istio Mesh and Gateway, and EKS-Style Patterns on Minikube](https://jithendar.com/blog/how-i-built-jithendar-com) |
| Test | [its files, as they ran](https://github.com/mrjithendar/moks-labs/tree/c107af7f3786/emulated/how-i-built-jithendar-com) |
| Finished | 2026-12-31 04:55:18 UTC |
| Ran on | Ubuntu 24.04 |
| Took | 33.0 s |
| Tools | python3 3.12.3 |

## Command and output

```text
$ python3 steps.py
Downloaded for this run, each against a fixed SHA-256, and removed at its end: etcd, kube-apiserver, kube-controller-manager, kube-scheduler, kwok, stages.yaml.
Kubernetes v1.37.4: an API server and its store on this machine, without nodes or containers.
Emulated nodes (KWOK v0.8.0): worker-1, worker-2. The control plane is real; nothing runs inside a pod.
        $ kubectl label node worker-1 kubernetes.io/hostname=worker-1 --overwrite
        | node/worker-1 not labeled
        prepare: give worker-1 its own hostname label, as a real node has
        $ kubectl label node worker-2 kubernetes.io/hostname=worker-2 --overwrite
        | node/worker-2 not labeled
        prepare: give worker-2 its own hostname label, as a real node has
        $ kubectl get nodes -o 'jsonpath={.items[*].spec.taints[*].key}'
        prepare: both nodes take pods. A new node stays closed for a moment, and the spread does not count a closed one
        $ kubectl apply -f site.yaml
        | deployment.apps/jithendar-com created
        prepare: apply the two-replica Deployment with required topology spread
        $ kubectl get deployment jithendar-com -o 'jsonpath={.status.readyReplicas}'
        | 2
        prepare: both replicas are ready, so the list of pods keeps its order
        $ kubectl get pods -l app=jithendar-com -o 'jsonpath={.items[0].spec.nodeName}'
        | worker-1
        the first replica is scheduled on a worker
        $ kubectl get pods -l app=jithendar-com -o 'jsonpath={.items[1].spec.nodeName}'
        | worker-2
        the second replica is scheduled on a worker
        $ kubectl get pods -l app=jithendar-com -o 'jsonpath={.items[1].spec.nodeName}'
        | worker-2
ok      article  with the required spread the two replicas do not share a node
        $ kubectl get deployment jithendar-com -o 'jsonpath={.spec.template.spec.topologySpreadConstraints[0].whenUnsatisfiable}'
        | DoNotSchedule
ok      article  the stored Deployment uses DoNotSchedule
        $ kubectl apply -f cron.yaml
        | cronjob.batch/seo-flow-gsc-sync created
        prepare: apply the flow trigger CronJob
        $ kubectl get cronjob seo-flow-gsc-sync -o 'jsonpath={.spec.schedule}|{.spec.timeZone}|{.spec.concurrencyPolicy}'
        | 10 6 * * *|Etc/UTC|Forbid
ok      article  the CronJob keeps schedule, time zone and concurrency policy
        $ kubectl get cronjob seo-flow-gsc-sync -o 'jsonpath={.spec.jobTemplate.spec.backoffLimit}|{.spec.jobTemplate.spec.activeDeadlineSeconds}'
        | 2|600
ok      article  the job template keeps backoffLimit 2 and activeDeadlineSeconds 600

Not tested: anything inside a container, and what the kubelet, the network and storage do. The nodes and pods only play their part.
Every check is as expected.
```

The test covers what its output lists. Addresses and names of machines are left out of the output.
