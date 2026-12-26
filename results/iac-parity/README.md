# OpenTofu and Terraform: the same plans, and each other's state

**Passed** in run 4.

| | |
| --- | --- |
| Article | [OpenTofu: A Practical Guide From a Real Terraform Setup](https://jithendar.com/blog/opentofu-guide-migrate-real-terraform-setup) |
| Test | [its files, as they ran](https://github.com/mrjithendar/moks-labs/tree/1f60e382c687/iac-parity) |
| Finished | 2026-12-23 03:32:44 UTC |
| Ran on | Ubuntu 24.04 |
| Took | 234.0 s |
| Tools | python3 3.12.3 |

## Command and output

```text
$ python3 test.py recompute out
date: 2026-12-23
system: Ubuntu 24.04.5 LTS, x86_64, 6 CPUs seen
terraform: 1.16.6
tofu: 1.13.11
trials: 3

Plans, compared step by step (terraform / tofu)
  same *  chain           create    2 create
  same *  chain           change    2 update
  same *  chain           rollback  2 update
  same *  chain           destroy   2 delete
  same *  count           create    2 create
  same *  count           change    2 create, 2 no-op
  same *  count           rollback  2 delete, 2 no-op
  same *  count           destroy   2 delete
  same *  for-each        create    3 create
  same *  for-each        change    2 create, 1 delete, 1 no-op, 1 update
  same *  for-each        rollback  1 create, 2 delete, 1 no-op, 1 update
  same *  for-each        destroy   3 delete
  same *  replace         create    2 create
  same *  replace         change    1 create+delete, 1 delete+create
  same *  replace         rollback  1 create+delete, 1 delete+create
  same *  replace         destroy   2 delete
  same *  ignore-changes  create    2 create
  same *  ignore-changes  change    1 no-op, 1 update
  same *  ignore-changes  rollback  1 no-op, 1 update
  same *  ignore-changes  destroy   2 delete
  0 of 20 steps are the same in every trial
  * 20 more are the same apart from an attribute that is null in one tool's plan and missing in the other's: store

One tool on the state the other wrote
  15 of 15  state last written by terraform: plans no change on the other's state
  15 of 15  state last written by tofu     : plans no change on the other's state
  15 of 15  state last written by terraform: changes and applies it
  15 of 15  state last written by tofu     : changes and applies it
  15 of 15  state last written by terraform: the first tool then reads it again, no change
  15 of 15  state last written by tofu     : the first tool then reads it again, no change
  15 of 15  state last written by terraform: the first tool rolls it back
  15 of 15  state last written by tofu     : the first tool rolls it back

required_version in a .tf file (terraform / tofu)
  >= 1.10, < 2.0   accepted / accepted
  >= 1.14          accepted / accepted
  < 1.14           refused / accepted
  ~> 1.13.0        refused / accepted

required_version in a .tofu file (terraform / tofu)
  >= 1.10, < 2.0   accepted / accepted
  >= 1.14          accepted / refused
  < 1.14           accepted / accepted
  ~> 1.13.0        accepted / accepted
  A tool that doesn't read the rule in such a file accepts everything.

The same test file, without a mocked provider
  terraform exit 0: Success! 3 passed, 0 failed.
  tofu      exit 0: Success! 3 passed, 0 failed.

Raw files (SHA-256)
  parity.csv   120f61cdf17b659d3dd9e6c03680e843956ae6551ace1f1f7f6ee7d32e6c7f6f
  state.csv    8608995fc8c153b6ed282e10b9e6432c96909b116195f7ce811f4ec3e41a0cf6
  plans.jsonl  0b6d56c291d9baae10f7a93170e20b6673adbcb72d12dd520fe3ad74ef10de17

Not tested: providers, the lock file, remote state, locking, drift in real infrastructure, mocked providers.
```

The test covers what its output lists. Addresses and names of machines are left out of the output.
