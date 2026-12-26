# Number grounding: whole-token matching and critical-number extraction from the article's code

Compares the commands and code of one article with what it says about them:

- The NUMBER regex and TRIVIAL_NUMBERS skip 0 to 3 and reduce '80%' and '80 ms' to the same token 80
- '10' is not supported by '2010' but is supported by a standalone 10
- '1.3' is not supported by '1.35'
- '1.2' is not supported by '1.2.3' or 'v11.2'
- '1,200' in a draft is supported by '1200' in a source
- '1.5' is not supported by '1,500,000', and '50' is not supported by 'half'
- 'Since 2019' fails when no source says 2019 and passes when one does

The files beside this one are all it runs.

Run it with `python3 test.py`. It takes about 1 minute.
