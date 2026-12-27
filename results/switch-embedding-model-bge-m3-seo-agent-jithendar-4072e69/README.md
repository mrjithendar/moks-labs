# bge-m3 migration: calibration table, stale-vector check and the article's arithmetic

**24 checks passed** in run 1.

| | |
| --- | --- |
| Article | [Changing the Embedding Model Under a Live RAG System: bge-small to bge-m3 on jithendar.com](https://jithendar.com/blog/switch-embedding-model-bge-m3-seo-agent-jithendar-com) |
| Test | [its files, as they ran](https://github.com/mrjithendar/moks-labs/tree/05a09419f8cf/articles/switch-embedding-model-bge-m3-seo-agent-jithendar-4072e69) |
| Finished | 2026-12-27 06:18:20 UTC |
| Ran on | Ubuntu 24.04 |
| Took | 0.0 s |
| Tools | python3 3.12.3 |

## Command and output

```text
$ python3 test.py
python 3.12.3
ok bge-small row is 0.66 / 0.80 / 0.66 / 0.95 / 0.93
ok bge-m3 row is 0.52 / 0.70 / 0.52 / 0.93 / 0.92
ok a model that isn't listed keeps bge-small's numbers
ok Calibration is frozen
ok mapped 0.523 appears as 0.52 in the table
ok mapped 0.699 appears as 0.7 in the table
ok mapped 0.916 appears as 0.92 in the table
ok mapped 0.933 appears as 0.93 in the table
ok code's bge-m3 cutoffs equal the rounded mapped values
ok interim Ask floor 0.52 equals the code's bge-m3 ask_min_score
ok bge-small's measured floor 0.59 is below the 0.66 production pins
ok a 384-d stored vector is stale for a 1024-d model
ok a 1024-d vector is not stale for bge-m3
ok an empty or missing vector is not stale
ok nothing is stale when the model has no dimension
ok 189 items give all 17,766 pairs
ok 40 chunks at 0.7 chunks/s take about a minute
ok 2,117 chunks at 0.7 chunks/s take about 50 minutes
ok three 300 s timeouts hold a reindex for 15 minutes
ok 400 items at one a second take about seven minutes
ok every setup adds 0.034 to 0.039 nDCG@10 over keyword in hybrid search
ok bge-m3 is best in vector-only search at 0.927
ok bge-m3 peaks at about three times bge-small's memory
ok bge-m3 is far slower per query and per chunk than bge-small
failed: 0
```

The test covers what its output lists. Addresses and names of machines are left out of the output.
