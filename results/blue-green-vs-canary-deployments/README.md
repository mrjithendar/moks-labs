# Deployment rollout defaults, revisions, stalled rollouts and rollout undo and pause, on an emulated Kubernetes

**17 checks passed** in run 1.

| | |
| --- | --- |
| Article | [Blue-Green vs Canary Deployments: How to Choose and Run Both](https://jithendar.com/blog/blue-green-vs-canary-deployments) |
| Test | [its files, as they ran](https://github.com/mrjithendar/moks-labs/tree/f1e1e88f509c/emulated/blue-green-vs-canary-deployments) |
| Finished | 2026-12-31 04:51:17 UTC |
| Ran on | Ubuntu 24.04 |
| Took | 54.0 s |
| Tools | python3 3.12.3 |

## Command and output

```text
$ python3 steps.py
Downloaded for this run, each against a fixed SHA-256, and removed at its end: etcd, kube-apiserver, kube-controller-manager, kube-scheduler, kwok, stages.yaml.
Kubernetes v1.37.4: an API server and its store on this machine, without nodes or containers.
Emulated nodes (KWOK v0.8.0): worker-1, worker-2. The control plane is real; nothing runs inside a pod.
        $ kubectl apply -f deploy.yaml
        | deployment.apps/nginx-deployment created
        Create the Deployment nginx-deployment with three replicas and no strategy field
        $ kubectl get deployment nginx-deployment -o 'jsonpath={.spec.strategy.type}'
        | RollingUpdate
ok      article  The article says RollingUpdate is the default strategy type, and the manifest sets none
        $ kubectl wait --for=condition=Available deployment nginx-deployment --timeout=90s
        | deployment.apps/nginx-deployment condition met
        Wait for the initial rollout to complete
        $ kubectl rollout history deployment/nginx-deployment
        | deployment.apps/nginx-deployment 
        | REVISION  CHANGE-CAUSE
        | 1         <none>
        Record the rollout history before any further change
        $ kubectl scale deployment nginx-deployment --replicas=5
        | deployment.apps/nginx-deployment scaled
        Scale the Deployment to five replicas
        $ kubectl rollout history deployment/nginx-deployment
        | deployment.apps/nginx-deployment 
        | REVISION  CHANGE-CAUSE
        | 1         <none>
ok      article  The article says scaling does not trigger a rollout, so the history is unchanged
        $ kubectl scale deployment nginx-deployment --replicas=3
        | deployment.apps/nginx-deployment scaled
        Scale the Deployment back to three replicas
        $ kubectl set image deployment/nginx-deployment nginx=nginx:1.26
        | deployment.apps/nginx-deployment image updated
        Change the Pod template by setting a new image
        $ kubectl rollout history deployment/nginx-deployment
        | deployment.apps/nginx-deployment 
        | REVISION  CHANGE-CAUSE
        | 1         <none>
        | 2         <none>
ok      article  The article says a change to the Pod template triggers a rollout and creates a new revision
        $ kubectl wait --for=condition=Available deployment nginx-deployment --timeout=90s
        | deployment.apps/nginx-deployment condition met
        Wait for the rollout of the new image to complete
        $ kubectl get replicasets -l app=nginx -o 'jsonpath={.items[*].spec.replicas}'
        | 0 3
ok      article  The article says the Deployment scales the new ReplicaSet up and the old one down
        $ kubectl apply -f deploy-v2.yaml
        | deployment.apps/nginx-deployment configured
        Apply a second version whose pods never become ready, with maxUnavailable 0 so the old version keeps serving
        $ kubectl get replicasets -l app=nginx -o 'jsonpath={.items[*].spec.replicas}'
        | 0 3 1
ok      article  The article says a rolling update runs several versions at the same time: the old ReplicaSet keeps its replicas and the new one is scaled up
        $ kubectl get pods -l app=nginx -o 'jsonpath={.items[*].status.phase}'
        | Running Running Running Running
ok      article  Pods of both versions run at the same time during the rolling update
        $ kubectl get deployment nginx-deployment -o 'jsonpath={.status.conditions[*].reason}'
        | MinimumReplicasAvailable ProgressDeadlineExceeded
ok      article  The article says Kubernetes takes no action on a stalled Deployment other than reporting the reason ProgressDeadlineExceeded
        $ kubectl get replicasets -l app=nginx -o 'jsonpath={.items[*].spec.replicas}'
        | 0 3 1
ok      article  The stalled Deployment keeps its old version serving: Kubernetes does not roll it back by itself
        $ kubectl rollout undo deployment/nginx-deployment
        | deployment.apps/nginx-deployment rolled back
        | Warning: resource deployments/nginx-deployment was previously managed with 'kubectl apply'. Rolling back will not update the kubectl.kubernetes.io/last-applied-configurat ...
ok      article  The article's native rollback, kubectl rollout undo, rolls the Deployment back
        $ kubectl wait --for=condition=Available deployment nginx-deployment --timeout=90s
        | deployment.apps/nginx-deployment condition met
        Wait for the rollback to complete
        $ kubectl rollout history deployment/nginx-deployment
        | deployment.apps/nginx-deployment 
        | REVISION  CHANGE-CAUSE
        | 1         <none>
        | 3         <none>
        | 4         <none>
ok      article  The article says each rollback updates the Deployment's revision, so the history now contains revision 4
        $ kubectl get deployment nginx-deployment -o 'jsonpath={.spec.template.spec.containers[0].image}'
        | nginx:1.26
ok      article  The rollback restored the previous version's image nginx:1.26
        $ kubectl rollout undo deployment/nginx-deployment --to-revision=1
        | deployment.apps/nginx-deployment rolled back
        | Warning: resource deployments/nginx-deployment was previously managed with 'kubectl apply'. Rolling back will not update the kubectl.kubernetes.io/last-applied-configurat ...
ok      article  The article's command kubectl rollout undo with --to-revision rolls back to a chosen revision
        $ kubectl get deployment nginx-deployment -o 'jsonpath={.spec.template.spec.containers[0].image}'
        | nginx:1.25
ok      article  After --to-revision=1 the image is the one from revision 1, nginx:1.25
        $ kubectl wait --for=condition=Available deployment nginx-deployment --timeout=90s
        | deployment.apps/nginx-deployment condition met
        Wait for the second rollback to complete
        $ kubectl rollout pause deployment/nginx-deployment
        | deployment.apps/nginx-deployment paused
ok      article  The article's kubectl rollout pause pauses th
…
```

The test covers what its output lists. Addresses and names of machines are left out of the output.
