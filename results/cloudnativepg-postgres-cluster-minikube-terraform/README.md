# Terraform postgres\_databases validations and tenant roles/databases local from the CloudNativePG article

**22 checks passed** in run 1.

| | |
| --- | --- |
| Article | [CloudNativePG on k3s with Terraform: One PostgreSQL Cluster for Every App](https://jithendar.com/blog/cloudnativepg-postgres-cluster-minikube-terraform) |
| Test | [its files, as they ran](https://github.com/mrjithendar/moks-labs/tree/dfa3eb175e10/articles/cloudnativepg-postgres-cluster-minikube-terraform) |
| Finished | 2026-12-27 06:45:23 UTC |
| Ran on | Ubuntu 24.04 |
| Took | 7.0 s |
| Tools | python3 3.12.3 |

## Command and output

```text
$ python3 test.py
Terraform v1.16.6
ok      the article's four-application map passes both validations
ok      one role per application
ok      roles are present, login and inherit
ok      connection limit defaults to 50
ok      each role reads its password from Secret db-<name>
ok      one database per application, owned by its own role
ok      databases use databaseReclaimPolicy retain
ok      connection_limit can be raised per application (120 and default 50)
ok      name accepted: 'a' (1 chars)
ok      name accepted: 'moks_2' (6 chars)
ok      name accepted: 'abbbbbbbbbbb' (48 chars)
ok      name refused with the article's message (capital letter)
ok      name refused with the article's message (starts with a digit)
ok      name refused with the article's message (contains a dash)
ok      name refused with the article's message (starts with underscore)
ok      name refused with the article's message (49 characters)
ok      reserved name refused: app
ok      reserved name refused: postgres
ok      reserved name refused: streaming_replica
ok      reserved name refused: cnpg_pooler_pgbouncer
ok      reserved name refused: template0
ok      reserved name refused: template1
failures: 0
```

The test covers what its output lists. Addresses and names of machines are left out of the output.
