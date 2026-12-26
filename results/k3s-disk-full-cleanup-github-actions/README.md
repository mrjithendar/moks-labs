# k3s disk cleanup: jq unused-image filter, prune retry logic, pod loop, masking, YAML

**23 checks passed** in run 1.

| | |
| --- | --- |
| Article | [k3s Disk Full? A Daily Cleanup Job from GitHub Actions: Unused Images, Finished Pods and journald](https://jithendar.com/blog/k3s-disk-full-cleanup-github-actions) |
| Test | [its files, as they ran](https://github.com/mrjithendar/moks-labs/tree/be4c0a7666f1/articles/k3s-disk-full-cleanup-github-actions) |
| Finished | 2026-12-26 06:21:52 UTC |
| Ran on | Ubuntu 24.04 |
| Took | 2.0 s |
| Tools | python3 3.12.3 |

## Command and output

```text
$ python3 test.py
bash: GNU bash, version 5.2.21(1)-release (x86_64-pc-linux-gnu)
jq: jq-1.7
yq: yq (https://github.com/mikefarah/yq/) version v4.55.1
python: 3.12.3
ok     jq filter: only unused images, used-by-exited/running containers and pinned skipped, sorted by size desc, name falls back tag->digest->id, size is a number
ok     jq filter: with no containers every non-pinned image is listed (pinned pause image still skipped)
ok     prune runs once as "k3s crictl --timeout 10m rmi --prune" when every line is Deleted
ok     removed counts the three Deleted lines
ok     journalctl --vacuum-size=200M and apt-get clean are called
ok     no error line printed when journalctl and apt-get succeed
ok     a non-Deleted line in the first pass triggers a second prune
ok     removed adds the Deleted lines of both passes (2+1=3)
ok     nothing to prune: one pass, removed=0
ok     failing journalctl prints "error journalctl --vacuum-size=200M failed"
ok     failing apt-get prints "error apt-get clean failed"
ok     every ExternalIP/InternalIP gets an ::add-mask:: line, Hostname entries do not
ok     kubectl is called with KUBECONFIG=$RUNNER_TEMP/kubeconfig and --request-timeout=20s get nodes -o json
ok     dry run (APPLY=false): lists Failed then Succeeded pods and never calls delete
ok     apply (APPLY=true): lists then deletes Failed pods, then Succeeded pods, with --wait=false
ok     workflow snippet is valid YAML
ok     schedule cron is "30 0 * * *"
ok     00:30 UTC is 06:00 in India (UTC+5:30)
ok     dry_run input is boolean, default false
ok     only input is a string, default pods,nodes
ok     concurrency group disk-cleanup with cancel-in-progress false
ok     kubelet drop-in parses with 75 / 65 / 168h
ok     imageMaximumGCAge 168h is one week (7 days)
failures: 0
```

The test covers what its output lists. Addresses and names of machines are left out of the output.
