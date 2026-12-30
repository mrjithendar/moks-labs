# Server-side dry run, strict field validation and Pod Security admission for generated manifests, on an emulated Kubernetes

**9 checks passed** in run 4.

| | |
| --- | --- |
| Article | [Review AI-generated Kubernetes manifests: the checks to run before they reach a cluster](https://jithendar.com/blog/review-ai-generated-kubernetes-manifests-the-checks-to-run-before-they-reach-a) |
| Test | [its files, as they ran](https://github.com/mrjithendar/moks-labs/tree/4f6e3e15add3/emulated/review-ai-generated-kubernetes-manifests-the-check-b91d336) |
| Finished | 2026-12-30 16:40:39 UTC |
| Ran on | Ubuntu 24.04 |
| Took | 41.0 s |
| Tools | python3 3.12.3 |

## Command and output

```text
$ python3 steps.py
Downloaded for this run, each against a fixed SHA-256, and removed at its end: etcd, kube-apiserver, kube-controller-manager, kube-scheduler, kwok, stages.yaml.
Kubernetes v1.37.4: an API server and its store on this machine, without nodes or containers.
Emulated nodes (KWOK v0.8.0): worker-1, worker-2. The control plane is real; nothing runs inside a pod.
        $ kubectl apply -f ns.yaml
        | namespace/psa-baseline created
        | namespace/psa-warn created
        | namespace/psa-restricted created
        prepare namespaces with Pod Security labels
        $ kubectl apply -f badfield.yaml
        | Error from server (BadRequest): error when creating "badfield.yaml": Pod in version "v1" cannot be handled as a Pod: strict decoding error: unknown field "spec.securityCo ...
ok      article  a container-level field placed at pod level is rejected by default strict validation
        $ kubectl apply --dry-run=server -f deploy.yaml
        | deployment.apps/web created (server dry run)
ok      article  server-side dry run of a valid Deployment is accepted
        $ kubectl get deployment web
        | Error from server (NotFound): deployments.apps "web" not found
ok      article  the dry run persisted nothing
        $ kubectl apply --dry-run=client -f deploy.yaml
        | deployment.apps/web created (dry run)
ok      article  client dry run only prints what would be sent
        $ kubectl apply --dry-run=server -f deploy.yaml -o 'jsonpath={.spec.strategy.type}'
        | RollingUpdate
ok      article  the server dry run returns defaulted fields the manifest never set
        $ kubectl apply --dry-run=server -f deploy.yaml -o 'jsonpath={.metadata.uid}'
        | 7d40b5b1-087d-45b1-804b-41c1b87a184b
        keep the uid shown by the dry run
        $ kubectl apply -f deploy.yaml
        | deployment.apps/web created
        apply for real
        $ kubectl get deployment web -o 'jsonpath={.metadata.uid}'
        | 1bca7f37-e5a7-4e09-8b68-ab9ba24b170c
ok      article  the real object has a different uid than the dry run showed
        $ kubectl apply --dry-run=server -f latest.yaml -n psa-restricted
        | Error from server (Forbidden): error when creating "latest.yaml": pods "latest" is forbidden: violates PodSecurity "restricted:latest": allowPrivilegeEscalation != false  ...
ok      article  Pod Security admission runs in a server dry run and refuses a pod in a namespace that enforces restricted
        $ kubectl apply --dry-run=server -f latest.yaml -n psa-baseline
        | pod/latest created (server dry run)
ok      article  Pod Security cannot refuse a :latest image, the baseline namespace accepts it
        $ kubectl apply --dry-run=server -f latest.yaml -n psa-warn
        | pod/latest created (server dry run)
        | Warning: would violate PodSecurity "restricted:latest": allowPrivilegeEscalation != false (container "c" must set securityContext.allowPrivilegeEscalation=false), unrestr ...
ok      article  a warn-mode label gives a warning on the dry run but does not block it

Not tested: anything inside a container, and what the kubelet, the network and storage do. The nodes and pods only play their part.
Every check is as expected.
```

The test covers what its output lists. Addresses and names of machines are left out of the output.
