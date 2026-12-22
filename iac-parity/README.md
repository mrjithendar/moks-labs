# OpenTofu and Terraform on the same configuration

**Status:** not run yet. The files in `made-up/` are invented and only check the report program.

**Question:** do both tools plan the same for the same files, and can each go on from a state file that the other wrote?

**What would count against it:** a step whose plan differs, a plan that deletes more with one tool, or a state file that
one tool refuses.

## Method

1. **Plans.** Five configurations in `cases/` go through create, change, rollback and destroy, with each tool, three
   times. A step is the same only if exit code and normalized plan match in every trial. Normalized means: from
   `show -json`, in address order, without the random `id` that `terraform_data` gives itself.
2. **State.** One tool creates, the other plans (nothing should change), changes and applies. Then the first tool reads
   that state again and rolls it back. In both directions, three times, with a checksum of the state before and after.
3. **Version rule and test files.** Four `required_version` constraints, and one `.tftest.hcl` file, once per tool.

The order of the tools alternates between trials. A trial that breaks stops the test, so no result is quietly missing.

## Raw files

| File | One row is |
| --- | --- |
| `parity.csv` | one plan: trial, tool, case, step, exit code, fingerprint of the normalized plan, actions, milliseconds |
| `state.csv` | one check across tools, or one version rule or test file: who wrote, who read, exit code, actions, state checksums |
| `plans.jsonl` | each different normalized plan in full |

The milliseconds include starting the tool and are not a speed comparison.

## Not tested

Providers other than the built-in `terraform_data`, so also no lock file; remote state and locking; drift in real
infrastructure; mocked providers. A same plan here says nothing about AWS or Helm.

## Repeat it

It needs Python 3.10 or newer, `terraform` and `tofu`. It uses no network, account or real state.

```bash
python3 test.py run out         # an estimated 10 minutes
python3 test.py recompute out   # the report, from the raw files
```

## Changes

- 2026-12-22: first version, before any run.
