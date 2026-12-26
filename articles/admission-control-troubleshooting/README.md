# jq filter for fail-closed parameterised policies and the k3s drop-in file content

Compares the commands and code of one article with what it says about them:

- The jq command lists policies whose failurePolicy is Fail and that have a paramKind, printing name, two spaces, then 'params: <Kind>'
- A policy with no failurePolicy is treated as Fail by that filter
- Policies with failurePolicy Ignore, or without a paramKind (absent or null), are not listed
- The printf command writes a drop-in file with key kube-apiserver-arg+ and a list entry disable-admission-plugins=ValidatingAdmissionPolicy

The files beside this one are all it runs.

Run it with `python3 test.py`. It takes about 1 minute.
