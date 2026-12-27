# why-killed.sh verdicts on fixture pods, and the OOM alert rule checked by promtool

**21 checks passed** in run 1.

| | |
| --- | --- |
| Article | [Kubernetes OOMKilled: was it the memory limit or the node, and what to fix](https://jithendar.com/blog/kubernetes-oomkilled) |
| Test | [its files, as they ran](https://github.com/mrjithendar/moks-labs/tree/ef47dc488f95/articles/kubernetes-oomkilled) |
| Finished | 2026-12-27 01:35:21 UTC |
| Ran on | Ubuntu 24.04 |
| Took | 1.0 s |
| Tools | python3 3.12.3 |

## Command and output

```text
$ python3 test.py
GNU bash, version 5.2.21(1)-release (x86_64-pc-linux-gnu)
jq-1.7
promtool, version 3.17.0 (branch: HEAD, revision: 09044a3c117f4690a75518ae0ef591a9c7181939)
POD                              CONTAINER  LAST END       LIMIT   WHO ENDED IT
limit-128                        app        OOMKilled 137  128Mi   LIMIT: went over its own limit
limit-256                        app        OOMKilled 137  256Mi   LIMIT: went over its own limit
limit-64                         app        OOMKilled 137  64Mi    LIMIT: went over its own limit
node-heap                        app        Error 139      512Mi   APP: ended by itself or by a signal. Read its log
probe-kill                       app        Error 137      64Mi    UNCLEAR: killed, reason not recorded. Read the kernel log
node-victim                      app        Error 137      none    NODE: ran out of memory at that moment
stale-event                      app        Error 137      none    UNCLEAR: killed, reason not recorded. Read the kernel log
eventtime-only                   app        Error 137      none    NODE: ran out of memory at that moment
other-node                       app        Error 137      64Mi    UNCLEAR: killed, reason not recorded. Read the kernel log
nolimit-oom                      app        OOMKilled 137  none    NODE: this container has no limit to hit
podlevel                         app        OOMKilled 137  256Mi   LIMIT: went over its own limit
init-oom                         setup      OOMKilled 137  128Mi   LIMIT: went over its own limit
now-dead                         app        Error 1        64Mi    APP: ended by itself or by a signal. Read its log
oom-in-node-event                app        OOMKilled 137  64Mi    NODE: ran out of memory at that moment
evict-mem                        -          Evicted        -       NODE: evicted by the kubelet, memory was low
evict-disk                       -          Evicted        -       evicted, but not for memory


ok      script runs to the end on fixture data
ok      header matches the article
ok      row limit-128 is printed exactly as in the article
ok      row limit-256 is printed exactly as in the article
ok      row limit-64 is printed exactly as in the article
ok      row node-heap is printed exactly as in the article
ok      row probe-kill is printed exactly as in the article
ok      node-victim: Error 137, limit none -> NODE: ran out of memory at that moment
ok      stale-event: Error 137, limit none -> UNCLEAR: killed, reason not recorded. Read the kernel log
ok      eventtime-only: Error 137, limit none -> NODE: ran out of memory at that moment
ok      other-node: Error 137, limit 64Mi -> UNCLEAR: killed, reason not recorded. Read the kernel log
ok      nolimit-oom: OOMKilled 137, limit none -> NODE: this container has no limit to hit
ok      podlevel: OOMKilled 137, limit 256Mi -> LIMIT: went over its own limit
ok      init-oom: OOMKilled 137, limit 128Mi -> LIMIT: went over its own limit
ok      now-dead: Error 1, limit 64Mi -> APP: ended by itself or by a signal. Read its log
ok      oom-in-node-event: OOMKilled 137, limit 64Mi -> NODE: ran out of memory at that moment
ok      evict-mem: Evicted, limit - -> NODE: evicted by the kubelet, memory was low
ok      evict-disk: Evicted, limit - -> evicted, but not for memory
ok      init container is listed under its own name
ok      a container that ended with exit 0 gets no row
Checking /var/lib/desktop/lab-box/test/work/73970381/tmp/tmp7kh2hlq5/rules.yml
  SUCCESS: 1 rules found

 
ok      promtool accepts the ContainerOOMKilled rule
```

The test covers what its output lists. Addresses and names of machines are left out of the output.
