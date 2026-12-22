# Environment

The benchmark ran in a throwaway cloud virtual machine, not on the lab desktop and not on a production cluster.
12 timed restores between 00:43 and 02:25 UTC on 22 December 2026.

- **Machine:** 4 vCPU (Intel Xeon, 2.10 GHz), 15 GB of memory, kernel 6.18.44
- **Kubernetes:** k3s v1.37.2+k3s1, one node, `local-path` storage
- **Built from their release tags:** CloudNativePG 1.30.1, Barman Cloud plugin 0.9.0 with its sidecar, PostgreSQL 18.7 and MinIO.
  The machine couldn't download the published images, so these are the same versions and not the same files.
- **PostgreSQL settings:** `archive_timeout` 5 min, `shared_buffers` 512 MB

## Worth knowing

- A first 1 GB pilot was stopped after 2 of 6 trials, because the script had changed and other work was running on the
  machine. It is in no number here.
- At 01:44 UTC, after the first 5 GB abrupt trial, the 1 GB source's archive was deleted to free disk space. Its results
  were already recorded.
- Failed trials: none. Nothing was dropped.
