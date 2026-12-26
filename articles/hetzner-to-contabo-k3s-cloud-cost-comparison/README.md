# k3s hosting cost table: sums, EUR conversion, ratios and size claims

Compares the commands and code of one article with what it says about them:

- The two ROWS in the article's costs.py snippet give €33.32 for Contabo (24-month) and €46.95 for Hetzner mk4
- The higher Contabo rate (5.50 + 3 × 7.50 + 4 × 2.73) is €38.92
- Dollar prices convert to the euro column at 1 EUR = 1.0957 USD
- Every ratio in the × Contabo column matches the euro price divided by €33.32
- The prose claims about the ratios hold: Hetzner cheap lines about two times, CPX six times, Vultr and DigitalOcean eight to nine times, AWS 16 to 30 times
- Contabo's 24-month and monthly prices keep the same 1.25 ratio on the three plans quoted
- The private network fee is €10.92 for four servers, about 28 % of the bill at the higher rate
- Contabo has 22 vCPU and 44 GB against mk4's 14 vCPU and 28 GB, about half as much again

The files beside this one are all it runs.

Run it with `python3 test.py`. It takes about 1 minute.
