# ValidatingAdmissionPolicy failurePolicy, paramKind, multiple bindings and matchConditions, on an emulated Kubernetes

**9 checks passed** in run 1.

| | |
| --- | --- |
| Article | [Admission control performance tuning: timeouts, scope, failurePolicy](https://jithendar.com/blog/admission-control-performance-tuning) |
| Test | [its files, as they ran](https://github.com/mrjithendar/moks-labs/tree/333eb9044d69/emulated/admission-control-performance-tuning) |
| Finished | 2026-12-31 04:28:51 UTC |
| Ran on | Ubuntu 24.04 |
| Took | 68.0 s |
| Tools | python3 3.12.3 |

## Command and output

```text
$ python3 steps.py
Downloaded for this run, each against a fixed SHA-256, and removed at its end: etcd, kube-apiserver, kube-controller-manager, kube-scheduler, kwok, stages.yaml.
Kubernetes v1.37.4: an API server and its store on this machine, without nodes or containers.
Emulated nodes (KWOK v0.8.0): worker-1, worker-2. The control plane is real; nothing runs inside a pod.
        $ kubectl create namespace test
        | namespace/test created
        create the test namespace that the policies are scoped to
        $ kubectl label namespace test vap-test=true
        | namespace/test labeled
        label the test namespace so bindings can scope to it
        $ kubectl create namespace params
        | namespace/params created
        create the namespace that holds the parameter ConfigMaps
        $ kubectl apply -f params.yaml
        | configmap/param-good created
        | configmap/param-bad created
        | configmap/param-good-2 created
        create the parameter ConfigMaps
        $ kubectl apply -f vap-policies.yaml
        | validatingadmissionpolicy.admissionregistration.k8s.io/misconfigured-param created
        | validatingadmissionpolicy.admissionregistration.k8s.io/check-configmap created
        | validatingadmissionpolicy.admissionregistration.k8s.io/mc-error created
        | validatingadmissionpolicy.admissionregistration.k8s.io/mc-false-error created
        create the four ValidatingAdmissionPolicies
        $ kubectl get validatingadmissionpolicies -o custom-columns=NAME:.metadata.name
        | NAME
        | check-configmap
        | mc-error
        | mc-false-error
        | misconfigured-param
        the policies are stored
        $ kubectl apply -f bindings-pass.yaml
        | validatingadmissionpolicybinding.admissionregistration.k8s.io/misconfig-binding created
        | validatingadmissionpolicybinding.admissionregistration.k8s.io/pass-binding created
        apply the first bindings: one for the misconfigured policy and one passing binding
        $ kubectl get validatingadmissionpolicybindings -o custom-columns=NAME:.metadata.name
        | NAME
        | misconfig-binding
        | pass-binding
        the first bindings are stored
        $ kubectl get validatingadmissionpolicy misconfigured-param -o 'jsonpath={.spec.failurePolicy}'
        | Fail
ok      article  a ValidatingAdmissionPolicy defaults to failurePolicy Fail, and the API server fills the default in when it stores the object
        $ kubectl create configmap cm-1 -n test
        | error: failed to create configmap: configmaps "cm-1" is forbidden: ValidatingAdmissionPolicy 'misconfigured-param' denied request: failed to configure policy: failed to f ...
ok      article  a VAP whose paramKind names a kind that does not exist counts as misconfigured, and its failurePolicy (the default Fail) rejects the matching write
        $ kubectl delete validatingadmissionpolicybinding misconfig-binding
        | validatingadmissionpolicybinding.admissionregistration.k8s.io "misconfig-binding" deleted
        remove the binding of the misconfigured policy
        $ kubectl create configmap cm-2 -n test
        | configmap/cm-2 created
ok      article  with a single matching binding whose parameter passes the validation, the write is admitted
        $ kubectl apply -f bindings-fail.yaml
        | validatingadmissionpolicybinding.admissionregistration.k8s.io/fail-binding created
        add a second binding for the same policy whose parameter fails the validation
        $ kubectl get validatingadmissionpolicybinding fail-binding -o 'jsonpath={.metadata.name}'
        | fail-binding
        the failing binding is stored
        $ kubectl create configmap cm-3 -n test
        | error: failed to create configmap: configmaps "cm-3" is forbidden: ValidatingAdmissionPolicy 'check-configmap' with binding 'fail-binding' denied request: parameter check ...
ok      article  when several bindings match one VAP, each match is evaluated and all must pass: with one passing and one failing parameter the write is rejected
        $ kubectl delete validatingadmissionpolicybinding fail-binding
        | validatingadmissionpolicybinding.admissionregistration.k8s.io "fail-binding" deleted
        remove the failing binding
        $ kubectl delete validatingadmissionpolicybinding pass-binding
        | validatingadmissionpolicybinding.admissionregistration.k8s.io "pass-binding" deleted
        remove the passing binding
        $ kubectl apply -f bindings-rest.yaml
        | validatingadmissionpolicybinding.admissionregistration.k8s.io/multi-binding created
        | validatingadmissionpolicybinding.admissionregistration.k8s.io/good-binding created
        | validatingadmissionpolicybinding.admissionregistration.k8s.io/mc-error-binding created
        | validatingadmissionpolicybinding.admissionregistration.k8s.io/mc-false-binding created
        apply the selector-based bindings
        $ kubectl get validatingadmissionpolicybindings -o custom-columns=NAME:.metadata.name
        | NAME
        | good-binding
        | mc-error-binding
        | mc-false-binding
        | multi-binding
        the selector-based bindings are stored
        $ kubectl delete validatingadmissionpolicybinding mc-error-binding
        | validatingadmissionpolicybinding.admissionregistration.k8s.io "mc-error-binding" deleted
        remove one matchCondition binding
        $ kubectl delete validatingadmissionpolicybinding mc-false-binding
        | validatingadmissionpolicybinding.admissionregistration.k8s.io "mc-false-binding" deleted
        remove the other matchCondition binding
        $ kubectl create configmap cm-4 -n test
        | error: failed to create configmap: configmaps "cm-4" is forbidden: ValidatingAdmissionPolicy 'check-configmap' with binding 'multi-binding' denied request: parameter chec ...
ok      article  when one binding matches several parameters, each match is evaluated and all must pass: the selector matches one passing and one
…
```

The test covers what its output lists. Addresses and names of machines are left out of the output.
