# Verify a Deployment rollout after kubectl apply: rollout status gate, progress deadline and undo, on an emulated Kubernetes

**11 checks passed** in run 4.

| | |
| --- | --- |
| Article | [kubectl apply succeeded but the app is down: verify the rollout in your pipeline](https://jithendar.com/blog/kubectl-apply-succeeded-but-the-app-is-down-verify-the-rollout-in-your-pipeline) |
| Test | [its files, as they ran](https://github.com/mrjithendar/moks-labs/tree/4f6e3e15add3/emulated/kubectl-apply-succeeded-but-the-app-is-down-verify-3266bab) |
| Finished | 2026-12-30 16:36:57 UTC |
| Ran on | Ubuntu 24.04 |
| Took | 65.0 s |
| Tools | python3 3.12.3 |

## Command and output

```text
$ python3 steps.py
Downloaded for this run, each against a fixed SHA-256, and removed at its end: etcd, kube-apiserver, kube-controller-manager, kube-scheduler, kwok, stages.yaml.
Kubernetes v1.37.4: an API server and its store on this machine, without nodes or containers.
Emulated nodes (KWOK v0.8.0): worker-1, worker-2. The control plane is real; nothing runs inside a pod.
        $ kubectl create namespace demo
        | namespace/demo created
        prepare the demo namespace
        $ kubectl apply -f web-good.yaml -n demo
        | deployment.apps/web created
        apply the working release
        $ kubectl rollout status deployment/web -n demo --timeout=60s
        | Waiting for deployment "web" rollout to finish: 0 of 2 updated replicas are available...
        | Waiting for deployment "web" rollout to finish: 1 of 2 updated replicas are available...
        | deployment "web" successfully rolled out
ok      article  the gate returns zero when the rollout completes
        $ kubectl get deployment web -n demo -o 'jsonpath={.spec.progressDeadlineSeconds}'
        | 10
ok      article  the deadline can be read back from the Deployment
        $ kubectl apply -f web-good.yaml -n demo
        | deployment.apps/web unchanged
ok      article  re-applying an unchanged manifest changes nothing
        $ kubectl apply -f web-broken.yaml -n demo
        | deployment.apps/web configured
ok      article  apply of the broken release succeeds with exit 0 and says configured
        $ kubectl rollout status deployment/web -n demo --timeout=40s
        | Waiting for deployment "web" rollout to finish: 1 out of 2 new replicas have been updated...
        | error: deployment "web" exceeded its progress deadline
ok      article  the gate exits non-zero when the rollout cannot finish
        $ kubectl get deployment web -n demo -o 'jsonpath={.status.conditions[?(@.type=="Progressing")].reason}'
        | ProgressDeadlineExceeded
ok      article  the controller reports ProgressDeadlineExceeded
        $ kubectl get deployment web -n demo -o 'jsonpath={.status.conditions[?(@.type=="Progressing")].status}'
        | False
ok      article  the Progressing condition has status False
        $ kubectl get deployment web -n demo -o 'jsonpath={.status.availableReplicas}'
        | 2
ok      article  the old pods keep serving while the new one fails
        $ kubectl get deployment web -n demo -o 'jsonpath={.spec.template.spec.containers[0].image}'
        | nginx:does-not-exist
        the broken image is in the template
        $ kubectl rollout undo deployment/web -n demo
        | deployment.apps/web rolled back
        | Warning: resource deployments/web was previously managed with 'kubectl apply'. Rolling back will not update the kubectl.kubernetes.io/last-applied-configuration annotatio ...
ok      article  rollout undo rolls back to the previous revision
        $ kubectl get deployment web -n demo -o 'jsonpath={.spec.template.spec.containers[0].image}'
        | nginx:1.25
ok      article  the pod template is restored to the previous image
        $ kubectl rollout status deployment/web -n demo --timeout=60s
        | deployment "web" successfully rolled out
ok      article  after the undo the rollout completes and the gate is green

Not tested: anything inside a container, and what the kubelet, the network and storage do. The nodes and pods only play their part.
Every check is as expected.
```

The test covers what its output lists. Addresses and names of machines are left out of the output.
