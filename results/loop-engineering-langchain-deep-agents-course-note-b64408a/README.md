# Four agent loops in plain Python: turn cap, graders, event handler and analyst

**11 checks passed** in run 1.

| | |
| --- | --- |
| Article | [Loop Engineering with LangChain Deep Agents: Four Loops, a Quiz and a Failed Lab](https://jithendar.com/blog/loop-engineering-langchain-deep-agents-course-notes) |
| Test | [its files, as they ran](https://github.com/mrjithendar/moks-labs/tree/1455a52b9fbe/articles/loop-engineering-langchain-deep-agents-course-note-b64408a) |
| Finished | 2026-12-27 06:14:23 UTC |
| Ran on | Ubuntu 24.04 |
| Took | 1.0 s |
| Tools | python3 3.12.3 |

## Command and output

```text
$ python3 test.py
python 3.12.3
ok tool always times out: max_turns_reached after six turns, empty output
ok without a failing tool the agent finishes on turn 1
ok vague grader: max_iterations_reached after 3 iterations, first feedback needs improvement
ok raising the retry limit on the vague grader only gives more failures
ok rubric grader: satisfied after 2 iterations, first feedback names both gaps
ok event handler runs the verification loop and keeps the ticket
ok analyst proposes one instruction per recurring gap
ok analyst keeps nothing when gaps recur in fewer runs than min_runs
before {'ambiguities': 5, 'assumptions': 0, 'questions': 0} after {'ambiguities': 5, 'assumptions': 5, 'questions': 5}
ok first-draft checks go from 5/15 to 15/15
ok before/after per criterion as in the article
ok no criterion got worse
```

The test covers what its output lists. Addresses and names of machines are left out of the output.
