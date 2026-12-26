# Skill frontmatter checker from the vendor-neutral harness article

**Passed** in run 1.

| | |
| --- | --- |
| Article | [Vendor-Neutral AI Coding Harness: How to Choose One](https://jithendar.com/blog/vendor-neutral-ai-coding-harness-how-to-choose-one) |
| Test | [its files, as they ran](https://github.com/mrjithendar/moks-labs/tree/71acba9990dc/articles/vendor-neutral-ai-coding-harness-how-to-choose-one) |
| Finished | 2026-12-26 06:39:48 UTC |
| Ran on | Ubuntu 24.04 |
| Took | 1.0 s |
| Tools | python3 3.12.3 |

## Command and output

```text
$ python3 test.py
3.12.3 (python3)
GNU bash, version 5.2.21(1)-release (x86_64-pc-linux-gnu)
ok: Step 1 prints exactly 'ok: review-terraform-plan'
ok: Step 1 exits with status 0 for the valid skill
ok: check flags: name does not match the directory name (exit status 1)
ok: check flags: name over 64 characters (exit status 1)
ok: check flags: name has characters other than lowercase letters, numbers and hyphens (exit status 1)
ok: check flags: name uses a reserved word (exit status 1)
ok: check flags: name uses a reserved word (exit status 1)
ok: check flags: XML tag in name or description (exit status 1)
ok: check flags: description empty or over 1024 characters (exit status 1)
ok: 64-character name and 1024-character description are not flagged for length
failures: 0
```

The test covers what its output lists. Addresses and names of machines are left out of the output.
