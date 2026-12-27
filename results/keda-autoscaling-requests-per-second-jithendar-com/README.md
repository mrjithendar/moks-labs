# Removing replicas from a Deployment: client-side apply drops to one pod, set-last-applied prevents it, on an emulated Kubernetes

**4 checks passed** in run 1.

| | |
| --- | --- |
| Article | [How KEDA Scales jithendar.com on Requests per Second, with CPU as a Backstop](https://jithendar.com/blog/keda-autoscaling-requests-per-second-jithendar-com) |
| Test | [its files, as they ran](https://github.com/mrjithendar/moks-labs/tree/92582bbdd6e0/emulated/keda-autoscaling-requests-per-second-jithendar-com) |
| Finished | 2026-12-27 06:05:52 UTC |
| Ran on | Ubuntu 24.04 |
| Took | 37.0 s |
| Tools | python3 3.12.3 |

## Command and output

```text
$ python3 steps.py
Downloaded for this run, each against a fixed SHA-256, and removed at its end: etcd, kube-apiserver, kube-controller-manager, kube-scheduler, kwok, stages.yaml.
Kubernetes v1.37.4: an API server and its store on this machine, without nodes or containers.
Emulated nodes (KWOK v0.8.0): worker-1, worker-2. The control plane is real; nothing runs inside a pod.
        $ kubectl apply -f ns.yaml
        | namespace/jithendar created
        create the namespace
        $ kubectl apply -f dep-v1.yaml
        | deployment.apps/jithendar-com created
        apply the Deployment with replicas: 2
        $ kubectl get deployment jithendar-com -n jithendar -o 'jsonpath={.spec.replicas}'
        | 2
ok      article  the Deployment starts with 2 replicas
        $ kubectl apply -f dep-v2.yaml
        | deployment.apps/jithendar-com configured
        apply the new manifest without replicas: kubectl removes the field and the Deployment defaults to one pod
        $ kubectl get deployment jithendar-com -n jithendar -o 'jsonpath={.spec.replicas}'
        | 1
ok      article  without the fix, the Deployment dropped to one replica
        $ kubectl delete deployment jithendar-com -n jithendar
        | deployment.apps "jithendar-com" deleted from jithendar namespace
        start over: delete the Deployment
        $ kubectl apply -f dep-v1.yaml
        | deployment.apps/jithendar-com created
        apply the old manifest with replicas: 2 again
        $ kubectl apply set-last-applied -f dep-v2.yaml -n jithendar
        | deployment.apps/jithendar-com configured
        the fix: rewrite the last-applied annotation from the new manifest
        $ kubectl apply view-last-applied deployment jithendar-com -n jithendar
        | apiVersion: apps/v1
        | kind: Deployment
        | metadata:
        |   name: jithendar-com
        |   namespace: jithendar
        | spec:
        |   selector:
        |     matchLabels:
        |       app: jithendar-com
        |   template:
        |     metadata:
        |       labels:
        |         app: jithendar-com
        |     spec:
        | ... 7 more lines
ok      article  the last-applied annotation no longer contains replicas
        $ kubectl apply -f dep-v2.yaml
        | deployment.apps/jithendar-com configured
        apply the manifest without replicas
        $ kubectl get deployment jithendar-com -n jithendar -o 'jsonpath={.spec.replicas}'
        | 2
ok      article  after the fix, the Deployment keeps its 2 replicas

Not tested: anything inside a container, and what the kubelet, the network and storage do. The nodes and pods only play their part.
Every check is as expected.
```

The test covers what its output lists. Addresses and names of machines are left out of the output.
