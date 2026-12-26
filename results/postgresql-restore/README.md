# PostgreSQL restore from an object store, without Kubernetes

**Passed** in run 1.

| | |
| --- | --- |
| Article | [K3s PostgreSQL disaster recovery: measured restore time and recoverable commit gap](https://jithendar.com/blog/k3s-postgresql-disaster-recovery-measured-restore-time) |
| Test | [its files, as they ran](https://github.com/mrjithendar/moks-labs/tree/558f4d8f8721/postgresql-recovery/desktop) |
| Finished | 2026-12-22 12:20:23 UTC |
| Ran on | Ubuntu 24.04 |
| Took | 1304.0 s |
| Tools | python3 3.12.3 |

## Command and output

```text
$ python3 restore_lab.py report
MOKS-Labs L08  2026-12-22T12:02:28Z  worker-4 desktop
postgres (PostgreSQL) 16.16 (Ubuntu 16.16-0ubuntu0.24.04.1) | barman-cloud-backup 3.10.0 | rclone v1.76.1
database 1.07 GB, 3,250,000 rows. Not measured: Kubernetes, the operator, image pulls, networked object storage

condition         trial  outcome   RTO s   RPO s  lost  data match
last-wal-archived     1   usable    18.2     1.3     0  True
abrupt                1   usable    27.3    68.0   641  True
last-wal-archived     2   usable    16.7     1.2     0  True
abrupt                2   usable    20.0    76.5   738  True
last-wal-archived     3   usable    19.6     1.2     0  True
abrupt                3   usable    24.7    82.9   751  True
last-wal-archived: median RTO 18.2 s, median RPO 1.2 s, 3 of 3 usable
abrupt: median RTO 24.7 s, median RPO 76.5 s, 3 of 3 usable
```

The test covers what its output lists. Addresses and names of machines are left out of the output.
