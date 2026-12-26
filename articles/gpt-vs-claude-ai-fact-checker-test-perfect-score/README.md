# Verify the article's miss-rate script output, the rule of 3, and its cost and count arithmetic

Compares the commands and code of one article with what it says about them:

- The hidden_miss_rate script prints exactly the six lines shown in the article
- 10 of 10 caught still allows a real miss rate of up to about 26%
- 59 of 59 caught gives at most a 5% miss rate at 95% confidence
- For more than 30 cases the miss rate is about 3 divided by the number of cases
- 18 true sentences checked twice give 36 checks, and 10 mistakes plus 18 true sentences give 28 labelled sentences
- GPT costs about a fifth of Sonnet per review in run 1, and about half in run 2
- The cost per review roughly doubled for GPT between run 1 and run 2
- The 40 reviews cost about $2.35 in total, going by the average cost table
- A 36 cent budget against about 6 cents per review is six times larger

The files beside this one are all it runs.

Run it with `python3 test.py`. It takes about 1 minute.
