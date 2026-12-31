# Group-prefix RBAC mapping and the impersonation can-i check for OIDC groups, on an emulated Kubernetes

**5 checks passed** in run 1.

| | |
| --- | --- |
| Article | [SSO for a self-hosted k3s cluster: choosing between Dex, Pinniped, Keycloak and native OIDC](https://jithendar.com/blog/sso-for-a-self-hosted-k3s-cluster-choosing-between-dex-pinniped-keycloak-and) |
| Test | [its files, as they ran](https://github.com/mrjithendar/moks-labs/tree/2af0320f1009/emulated/sso-for-a-self-hosted-k3s-cluster-choosing-between-fb5f1c1) |
| Finished | 2026-12-31 04:51:49 UTC |
| Ran on | Ubuntu 24.04 |
| Took | 17.0 s |
| Tools | python3 3.12.3 |

## Command and output

```text
$ python3 steps.py
Downloaded for this run, each against a fixed SHA-256, and removed at its end: etcd, kube-apiserver, kube-controller-manager, kube-scheduler, kwok, stages.yaml.
Kubernetes v1.37.4: an API server and its store on this machine, without nodes or containers.
Emulated nodes (KWOK v0.8.0): worker-1, worker-2. The control plane is real; nothing runs inside a pod.
        $ kubectl apply -f binding.yaml
        | clusterrolebinding.rbac.authorization.k8s.io/oidc-engineering-view created
        prepare the ClusterRoleBinding that names the prefixed group
        $ kubectl auth can-i list pods -n default --as=alice --as-group=oidc:engineering
        | yes
ok      article  a member of oidc:engineering, bound to view, may list pods
        $ kubectl auth can-i delete pods -n default --as=alice --as-group=oidc:engineering
        | no
ok      article  the view role allows reading pods but not deleting them
        $ kubectl auth can-i list pods -n default --as=alice
        | no
ok      article  the same user without the group is denied
        $ kubectl delete clusterrolebinding oidc-engineering-view
        | clusterrolebinding.rbac.authorization.k8s.io "oidc-engineering-view" deleted
        remove the correct binding so only the mistaken one remains
        $ kubectl apply -f mistake.yaml
        | clusterrolebinding.rbac.authorization.k8s.io/oidc-engineering-view-mistake created
        prepare a binding that names the unprefixed group, the mistake the article warns about
        $ kubectl auth can-i list pods -n default --as=alice --as-group=oidc:engineering
        | no
ok      article  a token group oidc:engineering is denied by a binding that names only engineering
        $ kubectl auth can-i list pods -n default --as=alice --as-group=engineering
        | yes
ok      open     the mistaken binding still grants the plain group name engineering

Not tested: anything inside a container, and what the kubelet, the network and storage do. The nodes and pods only play their part.
Every check is as expected.
```

The test covers what its output lists. Addresses and names of machines are left out of the output.
