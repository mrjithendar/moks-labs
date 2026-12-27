# ARC runner image tag check bug and dind values.yaml layout

**22 checks passed** in run 1.

| | |
| --- | --- |
| Article | [Self-Hosted GitHub Actions Runners on k3s with ARC: Every Issue I Hit](https://jithendar.com/blog/github-actions-runners-k3s-arc-terraform) |
| Test | [its files, as they ran](https://github.com/mrjithendar/moks-labs/tree/39585650a080/articles/github-actions-runners-k3s-arc-terraform) |
| Finished | 2026-12-27 06:11:24 UTC |
| Ran on | Ubuntu 24.04 |
| Took | 1.0 s |
| Tools | python3 3.12.3 |

## Command and output

```text
$ python3 test.py
GNU bash, version 5.2.21(1)-release (x86_64-pc-linux-gnu)
yq (https://github.com/mikefarah/yq/) version v4.55.1
sed (GNU sed) 4.9
Python 3.12.3
ok tag check passes when values.yaml names runner-version + 12 hex of the Dockerfile SHA-256 once
ok a changed Dockerfile gives a new tag, so the old tag in values.yaml is refused
ok a values.yaml without the image reports missing
ok with the tag on two lines the check fails with an error that shows the same tag twice (first line looks identical)
ok the sort -u edit was applied to the have= line
ok comparing unique values (sort -u) makes the check pass with two identical image lines
ok the article values.yaml has exactly two mk4-runner image lines (init container and runner), dind line not matched
ok the tag check run against the article values.yaml prints the tag twice and fails
ok values.yaml from the article parses as YAML
ok minRunners and maxRunners are unset
ok dind image is pinned as docker:<version>-dind
ok dind is privileged and a native sidecar (restartPolicy Always)
ok only the dind sidecar is privileged
ok startup probe runs docker info up to 24 times, 5 seconds apart
ok the runner waits up to 120 seconds for Docker
ok runner DOCKER_HOST points at the socket dockerd listens on
ok dockerd socket group comes from DOCKER_GROUP_GID=123
ok workspace, /tmp and the docker socket are mounted at the same paths in dind and runner
ok all five volumes are plain emptyDir
ok every mounted volume is declared
ok docker storage /var/lib/docker is on an emptyDir volume
ok the init container uses the same image as the runner container
failures: 0
```

The test covers what its output lists. Addresses and names of machines are left out of the output.
