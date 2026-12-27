# Four agent loops in plain Python: turn cap, graders, event handler and analyst

Compares the commands and code of one article with what it says about them:

- With a tool that always times out, the agent loop ends as max_turns_reached after six turns
- The vague grader 'needs improvement' never passes in three attempts, and raising the retry limit does not help
- The rubric grader names the missing sections and the run is satisfied on the second attempt
- The event handler runs the existing verification loop and keeps the ticket
- The analyst keeps gaps recurring in at least three of five runs and proposes one instruction per gap
- First-draft checks go from 5/15 to 15/15 with the proposed instructions and no criterion gets worse

The files beside this one are all it runs.

Run it with `python3 test.py`. It takes about 1 minute.
