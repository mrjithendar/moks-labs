# Check actionlint verdicts, the newest-commit step and lost-runs.sh from the concurrency article

Compares the commands and code of one article with what it says about them:

- actionlint accepts workflow files 1, 2 and 4
- actionlint rejects only the queue key in workflow 3 with the quoted message
- the 'Is this still the newest commit?' step lets the newest commit deploy
- the step refuses an older commit and prints the notice that the ref has moved on
- the step stops with an error when the remote cannot be reached
- lost-runs.sh lists the cancelled runs that have no jobs, in the columns shown, and skips cancelled runs that had jobs

The files beside this one are all it runs.

Run it with `python3 test.py`. It takes about 1 minute.
