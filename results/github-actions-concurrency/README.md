# Check actionlint verdicts, the newest-commit step and lost-runs.sh from the concurrency article

**12 checks passed** in run 1.

| | |
| --- | --- |
| Article | [GitHub Actions concurrency: which runs wait, which get cancelled and which never start](https://jithendar.com/blog/github-actions-concurrency) |
| Test | [its files, as they ran](https://github.com/mrjithendar/moks-labs/tree/9016c3ac47e8/articles/github-actions-concurrency) |
| Finished | 2026-12-26 14:16:29 UTC |
| Ran on | Ubuntu 24.04 |
| Took | 2.0 s |
| Tools | python3 3.12.3 |

## Command and output

```text
$ python3 test.py
git version 2.43.0
1.7.12
jq-1.7
GNU bash, version 5.2.21(1)-release (x86_64-pc-linux-gnu)
ok     actionlint accepts workflow file 1
ok     actionlint accepts workflow file 2
ok     actionlint accepts workflow file 4
ok     actionlint rejects workflow file 3
ok     actionlint message for queue is: unexpected key "queue" for "concurrency" section. expected one of "cancel-in-progress", "group"
ok     in file 3 actionlint rejects only the queue key (one error)
setup push exit 0 
ok     newest commit: step writes deploy=true
ok     older commit: step writes deploy=false
ok     older commit: step prints the notice that the ref has moved on
ok     unreachable remote: step stops with an error and does not allow the deploy
ok     lost-runs.sh lists cancelled runs without jobs (start, end, 7-char commit, event, run id; two spaces apart)
ok     lost-runs.sh skips a cancelled run that did start jobs

all statements ok
```

The test covers what its output lists. Addresses and names of machines are left out of the output.
