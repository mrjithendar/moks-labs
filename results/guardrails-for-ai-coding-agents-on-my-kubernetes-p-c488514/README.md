# Read-only RBAC guardrails for a coding agent ServiceAccount, checked with kubectl auth can-i and a denied write, on an emulated Kubernetes

**9 checks passed** in run 1.

| | |
| --- | --- |
| Article | [Guardrails for AI coding agents on my Kubernetes platform: why approval prompts aren't enough](https://jithendar.com/blog/guardrails-for-ai-coding-agents-on-my-kubernetes-platform-why-approval-prompts) |
| Test | [its files, as they ran](https://github.com/mrjithendar/moks-labs/tree/23df2a194432/emulated/guardrails-for-ai-coding-agents-on-my-kubernetes-p-c488514) |
| Finished | 2026-12-31 04:52:49 UTC |
| Ran on | Ubuntu 24.04 |
| Took | 20.0 s |
| Tools | python3 3.12.3 |

## Command and output

```text
$ python3 steps.py
Downloaded for this run, each against a fixed SHA-256, and removed at its end: etcd, kube-apiserver, kube-controller-manager, kube-scheduler, kwok, stages.yaml.
Kubernetes v1.37.4: an API server and its store on this machine, without nodes or containers.
Emulated nodes (KWOK v0.8.0): worker-1. The control plane is real; nothing runs inside a pod.
        $ kubectl create namespace demo
        | namespace/demo created
        create the demo namespace the article uses
        $ kubectl apply -f rbac.yaml
        | serviceaccount/coding-agent created
        | role.rbac.authorization.k8s.io/coding-agent-read created
        | rolebinding.rbac.authorization.k8s.io/coding-agent-read created
        apply the article's ServiceAccount, Role and RoleBinding
        $ kubectl create deployment web -n demo --image=example.com/web:1.0
        | deployment.apps/web created
        create a Deployment in demo as the target of the denied-write test
        $ kubectl auth can-i get pods -n demo --as=system:serviceaccount:demo:coding-agent
        | yes
ok      article  the ServiceAccount may get pods in demo: kubectl auth can-i answers yes
        $ kubectl auth can-i get pods --subresource=log -n demo --as=system:serviceaccount:demo:coding-agent
        | yes
ok      article  the ServiceAccount may get pod logs: can-i with --subresource=log answers yes
        $ kubectl auth can-i get secrets -n demo --as=system:serviceaccount:demo:coding-agent
        | no
ok      article  the ServiceAccount may not get secrets in demo: can-i answers no (and exits 1, as the article notes the quiet form does)
        $ kubectl auth can-i create pods -n demo --as=system:serviceaccount:demo:coding-agent
        | no
ok      article  the ServiceAccount may not create pods in demo: can-i answers no (and exits 1)
        $ kubectl auth can-i delete deployments -n demo --as=system:serviceaccount:demo:coding-agent
        | no
ok      article  the ServiceAccount may not delete deployments in demo: can-i answers no (and exits 1)
        $ kubectl auth can-i get pods -n kube-system --as=system:serviceaccount:demo:coding-agent
        | no
ok      article  the Role grants nothing outside demo, so getting pods in kube-system answers no (and exits 1)
        $ kubectl auth can-i --list -n demo --as=system:serviceaccount:demo:coding-agent
        | Resources                                       Non-Resource URLs                      Resource Names   Verbs
        | selfsubjectreviews.authentication.k8s.io        []                                     []               [create]
        | selfsubjectaccessreviews.authorization.k8s.io   []                                     []               [create]
        | selfsubjectrulesreviews.authorization.k8s.io    []                                     []               [create]
        | clustertrustbundles.certificates.k8s.io         []                                     []               [get list watch]
        | pods/log                                        []                                     []               [get list]
        | pods                                            []                                     []               [get list]
        | deployments.apps                                []                                     []               [get list]
        |                                                 [/.well-known/openid-configuration/]   []               [get]
        |                                                 [/.well-known/openid-configuration]    []               [get]
        |                                                 [/api/*]                               []               [get]
        |                                                 [/api]                                 []               [get]
        |                                                 [/apis/*]                              []               [get]
        |                                                 [/apis]                                []               [get]
        | ... 14 more lines
ok      article  auth can-i --list shows the pods and deployments grants and no secrets grant
        $ kubectl delete deployment web -n demo --as=system:serviceaccount:demo:coding-agent
        | Error from server (Forbidden): deployments.apps "web" is forbidden: User "system:serviceaccount:demo:coding-agent" cannot delete resource "deployments" in API group "apps ...
ok      article  the agent's write attempt as the ServiceAccount is refused by the API server
        $ kubectl get deployment web -n demo -o 'jsonpath={.metadata.name}'
        | web
ok      article  the Deployment web is unchanged after the denied write

Not tested: anything inside a container, and what the kubelet, the network and storage do. The nodes and pods only play their part.
Every check is as expected.
```

The test covers what its output lists. Addresses and names of machines are left out of the output.
