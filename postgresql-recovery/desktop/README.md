# The restore test on an Ubuntu desktop

`restore_lab.py` measures PostgreSQL's own restore from a local object store: backup, WAL archive, failure, restore.
There is no Kubernetes here, so the operator and image downloads are not measured.

- **It needs:** Python 3, `postgresql` and `barman-cli-cloud` from Ubuntu, [`rclone`](https://rclone.org), about 8 GB of
  free disk and about 25 minutes. No root, password or key.
- **It leaves:** the results in `~/l08-results`. Its working folder is removed at the end.

```bash
python3 restore_lab.py check     # what is installed
python3 restore_lab.py run       # 1 GB, 3 trials for each kind of failure
python3 restore_lab.py report    # the results as one table
```

[`lab.json`](lab.json) is the same test for a lab desktop that runs it by itself.

`send` is only for the owner of this lab: it hands the table and a picture of the terminal to their own site, and asks
first.

## Results

Six restores of a 1.07 GB database on 22 December 2026, on an Ubuntu 24.04 desktop with 6 CPUs. All six were usable, and
the data matched the source every time.

| Failure | Runs | Median restore | Fastest | Slowest | Median gap | Commits lost (median) |
| --- | --- | --- | --- | --- | --- | --- |
| Last WAL segment archived | 3 | 28.0 s | 25.4 s | 35.2 s | 1.4 s | 0 |
| Sudden | 3 | 28.2 s | 22.0 s | 29.5 s | 76.6 s | 687 |

The restore time runs from the start of the restore to the first committed write. The gap is the failure moment minus the
commit time of the last row that came back.

- **Versions:** PostgreSQL 16.16, barman-cloud 3.10.0, rclone 1.76.1.
- **Raw output:** [`results/report-2026-12-22.txt`](results/report-2026-12-22.txt), the script's own report. The records of
  the single trials stay on the desktop.
- **Not comparable with the CloudNativePG runs:** no Kubernetes, operator or image download here, another PostgreSQL
  version and another machine.
