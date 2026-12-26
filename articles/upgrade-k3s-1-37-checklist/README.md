# k3s upgrade checklist: jq policy filter, config file, tar backup and fatal count

Compares the commands and code of one article with what it says about them:

- The jq filter lists policies that fail closed (explicit Fail or no failurePolicy) and have a paramKind, as 'name params: Kind'
- The jq filter skips policies with failurePolicy Ignore or without paramKind
- The printf command writes a valid YAML config file with kube-apiserver-arg+ holding disable-admission-plugins=ValidatingAdmissionPolicy
- The SQLite backup tar command makes a dated .tar.gz holding the db folder and the token
- grep -c 'level=fatal' counts fatal lines and prints 0 when there are none
- The Gatekeeper values snippet is valid YAML with both settings false

The files beside this one are all it runs.

Run it with `python3 test.py`. It takes about 1 minute.
