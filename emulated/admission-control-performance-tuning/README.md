# ValidatingAdmissionPolicy failurePolicy, paramKind, multiple bindings and matchConditions, on an emulated Kubernetes

Compares the commands and code of one article with what it says about them:

- A ValidatingAdmissionPolicy defaults to failurePolicy Fail, and the API server fills the default in when it stores the object
- A VAP whose paramKind names a kind that does not exist counts as misconfigured, and its failurePolicy (the default Fail) rejects the matching writes
- With one matching binding whose parameter passes the validation, the write is admitted
- When several bindings match one VAP, each match is evaluated and all must pass, so one failing parameter rejects the write
- When one binding matches several parameters, each match is evaluated and all must pass, so one failing parameter rejects the write
- When every parameter a binding matches passes the validation, the write is admitted
- A matchCondition that errors, with none false, still stops the policy: with the default failurePolicy Fail the request is rejected
- With failurePolicy Ignore, an erroring matchCondition lets the request through
- One false matchCondition skips the policy even if another condition errors, and the write is admitted

It holds no program of its own: `steps.py`, the same file in every such test, runs the `kubectl` commands of `steps.json`. The control plane is real. The nodes and pods are emulated, so nothing runs inside a pod.

Run it with `python3 steps.py`. It takes about 3 minutes.
