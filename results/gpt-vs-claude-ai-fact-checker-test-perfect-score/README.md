# Verify the article's miss-rate script output, the rule of 3, and its cost and count arithmetic

**21 checks passed** in run 1.

| | |
| --- | --- |
| Article | [GPT-6.2 Sol vs Claude Sonnet 5.5 as fact-checkers: both scored 100%, and my test was the problem](https://jithendar.com/blog/gpt-vs-claude-ai-fact-checker-test-perfect-score) |
| Test | [its files, as they ran](https://github.com/mrjithendar/moks-labs/tree/481036863620/articles/gpt-vs-claude-ai-fact-checker-test-perfect-score) |
| Finished | 2026-12-26 07:32:47 UTC |
| Ran on | Ubuntu 24.04 |
| Took | 1.0 s |
| Tools | python3 3.12.3 |

## Command and output

```text
$ python3 test.py
3.12.3 python3
ok the script runs without error 
ok the script prints six lines 
ok output line 1 matches the article: '  10 of 10   caught: the real miss rate could still be 25.9%' 
ok output line 2 matches the article: '  20 of 20   caught: the real miss rate could still be 13.9%' 
ok output line 3 matches the article: '  30 of 30   caught: the real miss rate could still be 9.5%' 
ok output line 4 matches the article: '  59 of 59   caught: the real miss rate could still be 5.0%' 
ok output line 5 matches the article: ' 100 of 100  caught: the real miss rate could still be 3.0%' 
ok output line 6 matches the article: ' 300 of 300  caught: the real miss rate could still be 1.0%' 
ok 10 of 10 caught allows a miss rate up to about 26% 
ok 59 of 59 caught gives at most a 5% miss rate 
ok rule of 3: miss rate for n=59 is about 3/n 
ok rule of 3: miss rate for n=100 is about 3/n 
ok rule of 3: miss rate for n=300 is about 3/n 
ok 18 true sentences checked twice give 36 checks 
ok 10 planted mistakes + 18 true sentences = 28 labelled sentences 
ok 5 excerpts x 2 rounds x 2 models = 20 reviews per run, 40 over two runs 
ok GPT cost per review in run 1 is about a fifth of Sonnet's 
ok GPT cost per review in run 2 is about half of Sonnet's 
ok GPT cost per review roughly doubled from run 1 to run 2 
ok the 40 reviews cost about $2.35 in total 
ok a 36 cent budget against 6 cents per review is six times larger
```

The test covers what its output lists. Addresses and names of machines are left out of the output.
