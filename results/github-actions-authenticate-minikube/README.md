# CI ServiceAccount Role: kubectl auth can-i answers for a narrow namespaced Role, on an emulated Kubernetes

**10 checks passed** in run 1.

| | |
| --- | --- |
| Article | [How GitHub Actions Authenticates to My k3s Cluster](https://jithendar.com/blog/github-actions-authenticate-minikube) |
| Test | [its files, as they ran](https://github.com/mrjithendar/moks-labs/tree/4f44e88ba27a/emulated/github-actions-authenticate-minikube) |
| Finished | 2026-12-27 06:58:46 UTC |
| Ran on | Ubuntu 24.04 |
| Took | 31.0 s |
| Tools | python3 3.12.3 |

## Command and output

```text
$ python3 steps.py
Downloaded for this run, each against a fixed SHA-256, and removed at its end: etcd, kube-apiserver, kube-controller-manager, kube-scheduler, kwok, stages.yaml.
Kubernetes v1.37.4: an API server and its store on this machine, without nodes or containers.
Emulated nodes (KWOK v0.8.0): worker-1. The control plane is real; nothing runs inside a pod.
        $ kubectl apply -f ns.yaml
        | namespace/jithendar created
        create the namespace
        $ kubectl apply -f 80-ci-deployer.yaml
        | serviceaccount/github-ci-deployer created
        | role.rbac.authorization.k8s.io/github-ci-deployer created
        | rolebinding.rbac.authorization.k8s.io/github-ci-deployer created
        | secret/github-ci-deployer-token created
        apply the ServiceAccount, Role, RoleBinding and token Secret
        $ kubectl get secret github-ci-deployer-token -n jithendar '-o=jsonpath={.type}'
        | kubernetes.io/service-account-token
ok      article  the token Secret is stored with type kubernetes.io/service-account-token
        $ kubectl auth can-i patch deployment/jithendar-com -n jithendar --as=system:serviceaccount:jithendar:github-ci-deployer
        | yes
ok      article  the ServiceAccount can patch deployment/jithendar-com
        $ kubectl auth can-i patch deployment/seo-agent -n jithendar --as=system:serviceaccount:jithendar:github-ci-deployer
        | yes
ok      article  the ServiceAccount can patch deployment/seo-agent
        $ kubectl auth can-i patch deployment/moks-portal -n jithendar --as=system:serviceaccount:jithendar:github-ci-deployer
        | no
ok      article  the ServiceAccount cannot patch deployment/moks-portal
        $ kubectl auth can-i get secrets -n jithendar --as=system:serviceaccount:jithendar:github-ci-deployer
        | no
ok      article  the ServiceAccount cannot get secrets
        $ kubectl auth can-i create pods -n jithendar --as=system:serviceaccount:jithendar:github-ci-deployer
        | no
ok      article  the ServiceAccount cannot create pods
        $ kubectl auth can-i get pods -n kube-system --as=system:serviceaccount:jithendar:github-ci-deployer
        | no
ok      article  the ServiceAccount cannot get pods in kube-system
        $ kubectl auth can-i delete deployments -n jithendar --as=system:serviceaccount:jithendar:github-ci-deployer
        | no
ok      article  the ServiceAccount cannot delete deployments (no delete verb)
        $ kubectl auth can-i list deployments -n jithendar --as=system:serviceaccount:jithendar:github-ci-deployer
        | yes
ok      article  the ServiceAccount can read pods and list deployments in its namespace (rollout status)
        $ kubectl auth can-i watch pods -n jithendar --as=system:serviceaccount:jithendar:github-ci-deployer
        | yes
ok      article  the ServiceAccount can watch pods in its namespace

Not tested: anything inside a container, and what the kubelet, the network and storage do. The nodes and pods only play their part.
Every check is as expected.
```

The test covers what its output lists. Addresses and names of machines are left out of the output.
