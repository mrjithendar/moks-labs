# Argo CD sync waves and hooks: the order, and what is live after each failure, on an emulated Kubernetes

**25 checks passed** in run 1.

| | |
| --- | --- |
| Article | [Argo CD sync waves and hooks: the order, and what is live when a step fails](https://jithendar.com/blog/argocd-sync-waves) |
| Test | [its files, as they ran](https://github.com/mrjithendar/moks-labs/tree/65b68eff2547/argocd-sync-waves) |
| Finished | 2026-12-26 18:44:17 UTC |
| Ran on | Ubuntu 24.04 |
| Took | 229.0 s |
| Tools | python3 3.12.3 |

## Command and output

```text
$ python3 test.py
Downloaded for this run, each against a fixed SHA-256, and removed at its end: etcd, kube-apiserver, kube-controller-manager, kube-scheduler, kwok, stages.yaml, argocd, redis-server, argo-cd.yaml.
Kubernetes v1.37.4: an API server and its store on this machine, without nodes or containers.
Emulated nodes (KWOK v0.8.0): worker-1, worker-2. The control plane is real; nothing runs inside a pod.
Argo CD v3.6.7: its application controller and repository server, with a Git repository in this folder.

The article's example, synced twice
        The sync of the seven files: Succeeded
        | Job         preflight    Succeeded  PreSync   Reached expected number of succeeded pods
        | ConfigMap   shop-config  Synced               configmap/shop-config created
        | Service     db           Synced               service/db created
        | Deployment  db           Synced               deployment.apps/db created
        | Job         migrate      Succeeded  Sync      Reached expected number of succeeded pods
        | Service     web          Synced               service/web created
        | Deployment  web          Synced               deployment.apps/web created
        | Job         smoke-test   Succeeded  PostSync  Reached expected number of succeeded pods
ok      article  every manifest is applied and the sync succeeds, without the SyncFail hook
ok      article  the order is PreSync, wave -1, wave 0, the migration in wave 1, wave 2, PostSync
ok      article  each step is created after the one before it
ok      article  a second sync of the same commit runs all three hooks again
ok      article  and changes nothing else

Version 1, then version 2 with one bad step
ok      open     version 1 is live in every copy of the app
        After version 2
        | presync             Failed     SyncFail hook ran          config v1, api v1, web v1, ready: api v1, web v1
        | early-wave          Failed     SyncFail hook ran          config v2, api v2, web v1, ready: api v1, web v1
        | sync-hook           Failed     SyncFail hook ran          config v2, api v2, web v1, ready: api v2, web v1
        | postsync            Failed     SyncFail hook ran          config v2, api v2, web v2, ready: api v2, web v2
        | last-wave           Succeeded  SyncFail hook did not run  config v2, api v2, web v2, ready: api v2, web v1
        | unknown-kind        Failed     SyncFail hook did not run  config v1, api v1, web v1, ready: api v1, web v1
        | bad-value           Failed     SyncFail hook ran          config v2, api v2, web v2, ready: api v2, web v2
        | last-with-postsync  Failed     SyncFail hook ran          config v2, api v2, web v2, ready: api v2, web v1
ok      article  a PreSync hook fails: Failed, the SyncFail hook runs, version 1 is untouched
ok      article  a Deployment in an early wave never gets ready: Failed at its deadline, new config, old web app
ok      article  a Sync hook between two waves fails: Failed, new config, old web app
ok      article  a PostSync hook fails: Failed, and version 2 is live, not rolled back
ok      article  the last wave never gets ready and nothing comes after it: Succeeded, the SyncFail hook does not run, old web pods stay
ok      article  with a PostSync hook behind it, the sync waits for the last wave and fails
ok      article  an unknown kind: Failed before the start, the SyncFail hook does not run, version 1 is untouched
ok      article  `replicas: two` passes the dry run: config applied, migration run, and the sync fails only at wave 2
ok      article  in that sync the migration had run
ok      article  after the failed smoke test the app still shows Synced and Healthy

Mistakes that show no error
ok      article  `hook: Presync` with a small s: the Job is never created, not in the result, and the app is Synced
ok      article  `sync-wave: "one"` counts as wave 0, without a warning
ok      article  a wave without quotes is refused: contains non-string value in the map
        Jobs left after two syncs
        | default
        | failed
        | generated-bba6277-postsync-1798310620
        | generated-bba6277-postsync-1798310638
ok      article  no policy: the latest Job is left. HookSucceeded: nothing
ok      article  HookFailed: the first Job is left and didn't run again, and Argo CD reports it as Succeeded
ok      article  generateName: both Jobs are left, one more on each sync
ok      article  a plain Job can't be changed: the next release fails with `field is immutable`
ok      article  made a hook with the same name, the sync succeeds, the old Job is deleted and the new one does not run
ok      article  it runs on the next sync

Not tested: anything inside a pod, such as the password check, the migration and the smoke test themselves (this test decides which one fails), the times of a sync, automated sync with its retries and self-heal, rollbacks, app of apps, and the PreSync hook that needs its own app's config.
Every check is as expected.
```

The test covers what its output lists. Addresses and names of machines are left out of the output.
