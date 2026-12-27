# bge-m3 migration: calibration table, stale-vector check and the article's arithmetic

Compares the commands and code of one article with what it says about them:

- The calibration table holds bge-small 0.66/0.80/0.66/0.95/0.93 and bge-m3 0.52/0.70/0.52/0.93/0.92
- An unlisted model falls back to bge-small's numbers, and Calibration is frozen
- _stale flags a stored vector whose length differs from the model's dimension
- 189 items give 17,766 pairs
- 40 chunks at 0.7 chunks per second take about a minute, and 2,117 chunks about 50 minutes
- Three timeouts of 300 seconds hold a reindex for 15 minutes, and 400 items at one a second take about seven minutes
- Mapped cutoffs round to the table values
- Every setup in the benchmark table adds 0.034 to 0.039 nDCG@10 over keyword search in hybrid mode, and bge-m3 is best vector-only
- bge-m3 peaks at about three times bge-small's memory

The files beside this one are all it runs.

Run it with `python3 test.py`. It takes about 1 minute.
