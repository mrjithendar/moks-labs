# PostgreSQL recovery: how long it takes, and what is lost

Code and raw results behind a measured restore of PostgreSQL on K3s with CloudNativePG and the Barman Cloud plugin.
All data is synthetic. The logins in the code are fixed test values for throwaway services.

| Part | What it measures | Status |
| --- | --- | --- |
| [`cloudnativepg/`](cloudnativepg/) | A full restore through the operator, in a one-node k3s cluster | 12 of 12 restores measured, results in [`results/`](results/) |
| [`desktop/`](desktop/) | PostgreSQL's own restore, with no Kubernetes, on an Ubuntu desktop | 6 of 6 restores measured, results in [`desktop/`](desktop/#results) |

The two parts measure different things and use different PostgreSQL versions, so don't mix their numbers.

## CloudNativePG results

Restore time runs from `kubectl apply` to the first committed write.

| Database | Failure | Runs | Median | Fastest | Slowest | Commits lost (median) |
| --- | --- | --- | --- | --- | --- | --- |
| 1 GB | Last WAL segment archived | 3 | 55.0 s | 53.7 s | 56.4 s | 0 |
| 1 GB | Sudden | 3 | 54.3 s | 53.3 s | 55.2 s | 326 |
| 5 GB | Last WAL segment archived | 3 | 86.6 s | 82.1 s | 86.7 s | 0 |
| 5 GB | Sudden | 3 | 82.8 s | 78.9 s | 85.6 s | 270 |

Every restore passed the same checks: all rows of the big table match by count and hash, and the recovered commits have
no gap.

With a damaged archive (one run each, [`negative.json`](results/negative.json)):

- **A WAL segment written after the base backup was missing:** the restore finished in 56 s and the cluster reported a
  healthy state, 37 commits short of the same restore with the full archive.
- **The WAL segment the base backup ends with was missing:** the cluster never became usable, and the wait was stopped
  after 240 s.

## Limits

- One machine, one node, three runs for each case. The object store ran on the same node, so there was no network to cross.
- The images were already on the node. A real recovery also has to download them.
- A bigger database, a slower network or more WAL will change these times. Measure your own.

## Run it

You need a k3s node in a Docker container named `k3s`, with the operator, the plugin and the images from
[`ENVIRONMENT.md`](results/ENVIRONMENT.md) loaded. The steps that built those images are not in this repository.

```bash
docker exec -i k3s kubectl apply -f - < cloudnativepg/manifests/00-store.yaml
bash cloudnativepg/all.sh                                            # about 1 h 45 min
python3 cloudnativepg/summarize.py cloudnativepg/out results         # restore.csv and summary.json
```

The code is as it ran, except that `all.sh` now starts from its own folder. Check the results with
`cd results && sha256sum -c SHA256SUMS`.
