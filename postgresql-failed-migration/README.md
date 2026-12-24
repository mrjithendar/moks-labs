# A migration that fails halfway

Starts a throwaway PostgreSQL, runs migration files with plain `psql`, and looks at what is left after a failure: the
columns, the recorded version, the exit code, and what the next run does. The data is three made-up orders.

No migration tool is involved: this shows what PostgreSQL and `psql` do on their own. **Not** tested: what
a tool adds, GitHub Actions, the network path, OIDC, RDS or Aurora, and a restore.

Run it with `python3 test.py`, not as root. It needs PostgreSQL's server programs, listens on no network port and takes a
few seconds.
