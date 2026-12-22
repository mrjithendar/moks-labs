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

`send` is only for the owner of this lab: it hands the table and a picture of the terminal to their own site, and asks
first.

**Results:** none are in this repository yet.
