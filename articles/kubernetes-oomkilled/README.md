# why-killed.sh verdicts on fixture pods, and the OOM alert rule checked by promtool

Compares the commands and code of one article with what it says about them:

- The script prints the header and rows in the article's sample format for limit-128, limit-256, limit-64, node-heap and probe-kill
- An OOMKilled 137 container with a limit and no SystemOOM event on its node gets the LIMIT verdict
- An Error 137 container is NODE when a SystemOOM event on its own node is within 30 seconds, and UNCLEAR when the event is old or on another node
- An OOMKilled container without any limit gets the verdict that it has no limit to hit
- A pod-level memory limit is used when the container has none
- Init containers are checked, and containers that ended with exit 0 are left out
- Evicted pods are NODE only when the message mentions memory
- Exit code 139 is APP
- The ContainerOOMKilled alert rule is accepted by promtool

The files beside this one are all it runs.

Run it with `python3 test.py`. It takes about 1 minute.
