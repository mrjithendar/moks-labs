# Valkey post-renderer, tenant ACL Terraform and Helm list replacement

**17 checks passed** in run 4.

| | |
| --- | --- |
| Article | [Highly Available Valkey (Redis) on k3s with Sentinel and Terraform](https://jithendar.com/blog/valkey-redis-sentinel-minikube-terraform) |
| Test | [its files, as they ran](https://github.com/mrjithendar/moks-labs/tree/97d317d55f55/articles/valkey-redis-sentinel-minikube-terraform) |
| Finished | 2026-12-30 07:09:07 UTC |
| Ran on | Ubuntu 24.04 |
| Took | 4.0 s |
| Tools | python3 3.12.3 |

## Command and output

```text
$ python3 test.py
python 3.12.3
['Terraform v1.16.6']
['v4.3.2+g8346aaa']
ok     post-renderer inserts 'timeout tunnel 1h' right after 'timeout server 30s' with the same indentation
ok     post-renderer adds the line once, not after 'timeout client 30s'
ok     post-renderer copies tab indentation too
ok     post-renderer fails with exit 1 and a message when 'timeout server 30s' is missing
ok     ACL rule per tenant is '~* &* +@all -@admin -flushall -swapdb db=<databases>'
ok     user lines hold the SHA-256 of the password, never the password
ok     no plain password appears in the user lines
ok     checksum/acl is the SHA-1 of the user lines joined by newlines
ok     concat keeps the chart's extraConfig and appends the user lines
ok     passing only the user lines to Helm wipes 'appendonly yes' and the rest (a list replaces, it does not merge)
ok     passing the concatenated list keeps the defaults and adds the users
ok     the article's values.yaml snippets parse
ok     article's pytest test_sentinel_fails_over_and_the_master_proxy_hides_it passes against the shown values
ok     article's pytest test_queues_are_never_evicted_and_writes_are_durable passes against the shown values
ok     article's pytest test_tenants_are_terraform_variables_not_chart_values passes against the shown values
ok     k3s values run two pods with PDB minAvailable 1
ok     quorum 2, down-after 5000 ms, grace period 60 s
failures: 0
```

The test covers what its output lists. Addresses and names of machines are left out of the output.
