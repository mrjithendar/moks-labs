# Argo CD sync waves and hooks

Syncs the article's seven files with Argo CD's own controller, then breaks one step at a time and looks at what is live.

**It runs on an emulated Kubernetes.** The API server, the controllers, the scheduler and Argo CD v3.6.7 are the real programs. The
nodes and pods are not: nothing runs inside a pod. So the test decides which Job fails and which Deployment never gets ready,
and shows what Argo CD makes of it.

- the order: PreSync, wave -1, 0, 1, 2, PostSync, and which hooks run again on a second sync
- version 1, then a version 2 in which the PreSync hook, an early wave, a Sync hook, the last wave or the PostSync hook fails,
  or a manifest is wrong: the result of the sync, whether the SyncFail hook ran, and which versions are applied and ready
- mistakes that show no error: `Presync` with a small s, a wave that is no number, a policy that keeps a Job from running again

A hook has a new name in version 2. With the same name, one of three trial runs reported a failing smoke test as passed: Argo CD
had most likely taken the last version's finished Job for the new one.

**Not** tested: what the Jobs do in their containers, the times of a sync, automated sync with retries and self-heal, rollbacks,
and app of apps.

Run it with `python3 test.py`. It needs `kubectl`, `git` and `openssl`, takes about three minutes, downloads up to 600 MB into a
temporary folder (`programs.py`, `nodes.py`) and removes it at the end, so nothing stays installed.
