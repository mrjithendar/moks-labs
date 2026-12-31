# Checksum annotation change rolls a Deployment; a ConfigMap-only change does not, on an emulated Kubernetes

**7 checks passed** in run 2.

| | |
| --- | --- |
| Article | [Pods still running the old ConfigMap? Checksum annotations, hashed names or a reloader](https://jithendar.com/blog/pods-still-running-the-old-configmap-checksum-annotations-hashed-names-or-a) |
| Test | [its files, as they ran](https://github.com/mrjithendar/moks-labs/tree/c107af7f3786/emulated/pods-still-running-the-old-configmap-checksum-anno-132352e) |
| Finished | 2026-12-31 05:35:08 UTC |
| Ran on | Ubuntu 24.04 |
| Took | 38.0 s |
| Tools | python3 3.12.3 |

## Command and output

```text
$ python3 steps.py
Downloaded for this run, each against a fixed SHA-256, and removed at its end: etcd, kube-apiserver, kube-controller-manager, kube-scheduler, kwok, stages.yaml.
Kubernetes v1.37.4: an API server and its store on this machine, without nodes or containers.
Emulated nodes (KWOK v0.8.0): worker-1, worker-2. The control plane is real; nothing runs inside a pod.
        $ kubectl create namespace shop
        | namespace/shop created
        create the shop namespace
        $ kubectl apply -f cm.yaml
        | configmap/web-config created
        apply the ConfigMap web-config with LOG_LEVEL=info
        $ kubectl apply -f deploy-old.yaml
        | deployment.apps/web created
        apply the Deployment web, two replicas consuming the ConfigMap through envFrom, with the old checksum annotation
        $ kubectl wait deployment/web --for=condition=Available -n shop --timeout=120s
        | deployment.apps/web condition met
        wait until both web pods are available
        $ kubectl get deploy web -n shop -o 'jsonpath={.spec.template.spec.containers[0].envFrom}'
        | [{"configMapRef":{"name":"web-config"}}]
ok      article  an envFrom configMapRef entry marks web as an env-var consumer, the case where a config change needs a pod restart
        $ kubectl get pods -n shop -l app=web -o 'jsonpath={.items[*].metadata.name}'
        | <pod> <pod>
        record the pod names of the old generation
        $ kubectl apply -f deploy-new.yaml
        | deployment.apps/web configured
ok      article  applying a changed checksum annotation is a pod template change, so the Deployment rolls
        $ kubectl rollout status deployment/web -n shop
        | Waiting for deployment "web" rollout to finish: 1 out of 2 new replicas have been updated...
        | Waiting for deployment "web" rollout to finish: 1 out of 2 new replicas have been updated...
        | Waiting for deployment "web" rollout to finish: 1 out of 2 new replicas have been updated...
        | Waiting for deployment "web" rollout to finish: 1 old replicas are pending termination...
        | Waiting for deployment "web" rollout to finish: 1 old replicas are pending termination...
        | deployment "web" successfully rolled out
ok      article  rollout status reports the rollout of deployment/web succeeded
        $ kubectl get pods -n shop -l app=web -o 'jsonpath={.items[*].metadata.name}'
        | <pod> <pod>
ok      article  the pods were replaced: the new pod names differ from the previous generation
        $ kubectl get pods -n shop -l app=web -o custom-columns=ANN:.metadata.annotations
        | ANN
        | map[checksum/config:60303ae22b998861bce3b28f33eec1be758a213c86c93c076dbe9f558c11c752]
        | map[checksum/config:60303ae22b998861bce3b28f33eec1be758a213c86c93c076dbe9f558c11c752]
ok      article  the new pods carry the new checksum annotation, different from the old one
        $ kubectl patch configmap web-config -n shop -p '{"data":{"LOG_LEVEL":"debug"}}'
        | configmap/web-config patched
        change only the ConfigMap data, not the pod template
        $ kubectl get pods -n shop -l app=web -o 'jsonpath={.items[*].metadata.name}'
        | <pod> <pod>
ok      article  the same web pods are still running after the ConfigMap change: changing the config alone rolls nothing
        $ kubectl apply -f cm-immutable.yaml
        | configmap/locked-config created
        apply an immutable ConfigMap
        $ kubectl apply -f cm-immutable-updated.yaml
        | The ConfigMap "locked-config" is invalid: data: Forbidden: field is immutable when `immutable` is set
ok      article  an immutable ConfigMap cannot be mutated, the API server refuses the changed data

Not tested: anything inside a container, and what the kubelet, the network and storage do. The nodes and pods only play their part.
Every check is as expected.
```

The test covers what its output lists. Addresses and names of machines are left out of the output.
