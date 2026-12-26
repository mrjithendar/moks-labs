# Terraform: what sensitive and ephemeral leave in state and plan

**8 checks passed** in run 2.

| | |
| --- | --- |
| Article | [Keeping secrets out of Terraform state](https://jithendar.com/blog/keeping-secrets-out-of-terraform-state) |
| Test | [its files, as they ran](https://github.com/mrjithendar/moks-labs/tree/54dcb71cb1b8/terraform-state-secrets) |
| Finished | 2026-12-24 06:47:49 UTC |
| Ran on | Ubuntu 24.04 |
| Took | 3.0 s |
| Tools | python3 3.12.3 |

## Command and output

```text
$ python3 test.py
Terraform 1.16.6
ok      the plan on screen says (sensitive value) and not the canary
ok      the apply works and doesn't print the canary
ok      terraform show -json finds it in the state
ok      terraform show -json tfplan finds it in the saved plan
ok      terraform.tfstate holds it as plain text
        on 3 lines (one of them from this test's extra output)
ok      a raw search of the plan file finds nothing: the trap
ok      terraform output hides it, -raw and -json print it
ok      an ephemeral value is refused where it would be stored

Every check matches
Not tested: write-only arguments of a real provider, which need the AWS provider and an account.
```

The test covers what its output lists. Addresses and names of machines are left out of the output.
