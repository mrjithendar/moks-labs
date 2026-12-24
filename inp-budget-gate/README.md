# The INP budget gate

Runs the article's `check-inp.mjs`, unchanged, with made-up `inp.json` files and budgets, and compares its exit codes with
what the article says. It also tries settings and command lines that turn a slow result green.

**Not** tested: the Playwright script and Lighthouse, because the lab has no browser. So this measures no INP, and a passed
run says nothing about the speed of a page.

Run it with `python3 test.py`. It needs Node.js and `bash`, and takes a few seconds.
