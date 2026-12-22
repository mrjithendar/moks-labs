# MOKS-Labs

Code and raw results behind the measurements in articles on [jithendar.com](https://jithendar.com).
Every lab uses synthetic data and throwaway machines, and says where it ran and what it didn't measure.

| Lab | What it answers |
| --- | --- |
| [PostgreSQL recovery](postgresql-recovery/) | How long does a restore take on K3s, and which commits are lost? |

## Tests that run by themselves

A folder with a `lab.json` is a test that the lab desktop can run without anyone typing. The file names the article, the
tools it needs, how long it may take and the exact commands. The desktop runs only what is on `main`, as a user with no
access to anything else, and hands the output to the article's review page. Publishing stays a person's decision.

Licensed under the [MIT License](LICENSE).
