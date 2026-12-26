# Perfect-score miss-rate script, rule of three and arithmetic claims from the AI fact-checker article

Compares the commands and code of one article with what it says about them:

- The hidden_miss_rate script prints exactly the six lines shown in the article
- 10 of 10 caught still allows a miss rate of up to about 26%, and 59 of 59 gives 5.0%
- A reviewer missing one in four could pass 10 of 10 with probability above 5%
- For more than 30 cases, dividing 3 by the number of cases approximates the bound
- 10 mistakes plus 18 true sentences make 28, and 18 true sentences checked twice give 36 checks
- Two models, five excerpts and two rounds give 20 reviews per run
- GPT cost per review in run 1 was about a fifth of Sonnet, and about half in run 2
- The 36 cent budget was six times the 6 cent measured cost

The files beside this one are all it runs.

Run it with `python3 test.py`. It takes about 1 minute.
