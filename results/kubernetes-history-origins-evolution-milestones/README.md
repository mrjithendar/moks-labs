# Deployment self-healing, stable API groups and Pod Security levels from the Kubernetes history article, on an emulated Kubernetes

**9 checks passed** in run 1.

| | |
| --- | --- |
| Article | [Kubernetes: How It Started, How It Evolved, and the Milestones That Shaped It](https://jithendar.com/blog/kubernetes-history-origins-evolution-milestones) |
| Test | [its files, as they ran](https://github.com/mrjithendar/moks-labs/tree/f1bc77a17268/emulated/kubernetes-history-origins-evolution-milestones) |
| Finished | 2026-12-27 07:05:01 UTC |
| Ran on | Ubuntu 24.04 |
| Took | 29.0 s |
| Tools | python3 3.12.3 |

## Command and output

```text
$ python3 steps.py
Downloaded for this run, each against a fixed SHA-256, and removed at its end: etcd, kube-apiserver, kube-controller-manager, kube-scheduler, kwok, stages.yaml.
Kubernetes v1.37.4: an API server and its store on this machine, without nodes or containers.
Emulated nodes (KWOK v0.8.0): worker-1, worker-2. The control plane is real; nothing runs inside a pod.
        $ kubectl apply -f deploy.yaml
        | deployment.apps/web created
        apply the article's Deployment manifest
        $ kubectl get deployment web -o 'jsonpath={.status.readyReplicas}'
        | 3
ok      article  three replicas become ready
        $ kubectl get pods -l app=web -o 'jsonpath={.items[0].metadata.name}'
        | <pod>
        pick one Pod of the Deployment
        $ kubectl delete pod <pod>
        | pod "<pod>" deleted from default namespace
        delete that Pod
        $ kubectl get pods -l app=web -o 'jsonpath={.items[*].metadata.name}'
        | <pod> <pod> <pod>
ok      article  the deleted Pod is replaced by a different one
        $ kubectl get deployment web -o 'jsonpath={.status.readyReplicas}'
        | 3
ok      article  three Pods are ready again after the controller created a third
        $ kubectl api-resources --api-group=apps -o name
        | controllerrevisions.apps
        | daemonsets.apps
        | deployments.apps
        | replicasets.apps
        | statefulsets.apps
ok      article  Deployments, ReplicaSets, DaemonSets and StatefulSets are in apps/v1
        $ kubectl api-resources --api-group=batch -o name
        | cronjobs.batch
        | jobs.batch
ok      article  Job and CronJob are in batch
        $ kubectl api-resources --api-group=apiextensions.k8s.io -o name
        | customresourcedefinitions.apiextensions.k8s.io
ok      article  CustomResourceDefinitions are served
        $ kubectl api-resources --api-group=policy -o name
        | poddisruptionbudgets.policy
ok      article  the policy group is served but has no PodSecurityPolicy (removed)
        $ kubectl create namespace psa-restricted
        | namespace/psa-restricted created
        make a restricted namespace
        $ kubectl label namespace psa-restricted pod-security.kubernetes.io/enforce=restricted
        | namespace/psa-restricted labeled
        enforce the restricted level
        $ kubectl create namespace psa-privileged
        | namespace/psa-privileged created
        make a privileged namespace
        $ kubectl label namespace psa-privileged pod-security.kubernetes.io/enforce=privileged
        | namespace/psa-privileged labeled
        enforce the privileged level
        $ kubectl apply -f plain.yaml -n psa-restricted
        | Error from server (Forbidden): error when creating "plain.yaml": pods "plain-pod" is forbidden: violates PodSecurity "restricted:latest": allowPrivilegeEscalation != fals ...
ok      article  Pod Security Admission refuses a Pod that violates the restricted level in a restricted namespace
        $ kubectl apply -f plain.yaml -n psa-privileged
        | pod/plain-pod created
ok      article  the same Pod is accepted in a privileged namespace

Not tested: anything inside a container, and what the kubelet, the network and storage do. The nodes and pods only play their part.
Every check is as expected.
```

The test covers what its output lists. Addresses and names of machines are left out of the output.
