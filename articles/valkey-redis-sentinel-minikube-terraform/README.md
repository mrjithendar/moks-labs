# Valkey post-renderer, tenant ACL Terraform and Helm list replacement

Compares the commands and code of one article with what it says about them:

- The post-renderer adds 'timeout tunnel 1h' right after 'timeout server 30s', with the same indentation
- The post-renderer exits 1 with a message when 'timeout server 30s' is not in the rendered chart
- The tenant ACL expression yields '~* &* +@all -@admin -flushall -swapdb db=...' with the database list per application
- Each user line carries the SHA-256 of the password and the checksum/acl annotation is the SHA-1 of the joined lines
- A Helm list replaces rather than merges, and concatenating in Terraform keeps appendonly yes and the rest
- The article's shown pytest assertions hold against the shown values.yaml (replicaCount, PDB, eviction policy, no user lines)
- The shown values describe two pods, quorum 2, PDB minAvailable 1 and a 60 s grace period

The files beside this one are all it runs.

Run it with `python3 test.py`. It takes about 2 minutes.
