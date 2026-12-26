# LLM API pricing article: table arithmetic and key statistics are consistent

Compares the commands and code of one article with what it says about them:

- The cost-per-request table (2,000 in, 500 out) matches the formula applied to the price table, per request and per 1,000 requests
- The cost-per-request table is sorted from cheapest to most expensive
- Claude Haiku 5.5 (short prompts) and gpt-6-luna are the cheapest at their providers and cost exactly $0.10 in and $0.50 out
- $40 is the top output rate and only Claude Fable 5.2 and gpt-6.3-astra charge it, while Gemini Carbon tops Google at $20
- Gemini 3.8 Flash goes from $0.75/$3.75 to $1.50/$7.50, which is double
- DeepSeek off-peak rates are half the peak rates, with deepseek-flash at $0.15/$0.60 against $0.30/$1.20
- Cached input costs 2% to 25% of the input price, with the low end at deepseek-flash and the high end at grok-4.7
- The table covers six providers
- Batch and long-prompt thresholds in the key statistics match the discounts table
- Claude Haiku 5.5 over 100,000 tokens costs more than under it

The files beside this one are all it runs.

Run it with `python3 test.py`. It takes about 1 minute.
