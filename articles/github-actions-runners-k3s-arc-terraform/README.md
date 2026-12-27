# ARC runner image tag check bug and dind values.yaml layout

Compares the commands and code of one article with what it says about them:

- The tag is the runner version plus the first 12 hex characters of the Dockerfile's SHA-256, and the check passes when values.yaml names exactly that tag once
- A changed Dockerfile means the old tag is refused
- With the init container using the same image, the have= line holds the tag twice, so the check fails with an error that prints the same tag twice
- Comparing unique values (sort -u) fixes the check
- The article's values.yaml matches two image lines for the mk4-runner image and the dind image is not matched
- minRunners and maxRunners are unset
- dind is a pinned docker:X.Y.Z-dind native sidecar (restartPolicy Always), privileged, and the only privileged container
- The startup probe runs docker info up to 24 times, 5 seconds apart, and the runner waits 120 seconds for Docker
- Workspace, /tmp and the docker socket are mounted at the same paths in dind and runner, all volumes are emptyDir
- The init container uses the same image as the runner

The files beside this one are all it runs.

Run it with `python3 test.py`. It takes about 1 minute.
