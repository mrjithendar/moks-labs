# How fast are bge-m3 and small language models on two shared vCPUs?

**Passed** in run 5.

| | |
| --- | --- |
| Article | [AI on Plain CPUs: Embedding and LLM Speed on Small k3s Nodes (2026 Benchmarks)](https://jithendar.com/blog/cpu-ai-inference-benchmarks-k3s-statistics) |
| Test | [its files, as they ran](https://github.com/mrjithendar/moks-labs/tree/f7d708fa16ed/cpu-ai-inference) |
| Finished | 2026-12-25 02:37:34 UTC |
| Ran on | Ubuntu 24.04 |
| Took | 779.0 s |
| Tools | python3 3.12.3 |

## Command and output

```text
$ python3 test.py recompute out
date: 2026-12-25
system: Ubuntu 24.04.5 LTS, x86_64, kernel 6.8.0-155-generic
cpu: AMD EPYC Processor (with IBPB), 6 vCPUs on the machine, 2 for this test
memory limit: 4096 MiB
ollama: 0.40.16, 2 threads, context 2048, one request at a time, no GPU
model: bge-m3:567m, manifest 790764642607, 1158 MB on disk
model: qwen2.5:0.5b, manifest a8b0c5157701, 398 MB on disk
model: qwen3:0.6b, manifest 7df6b6e09427, 523 MB on disk
model: llama3.2:1b, manifest baf6a787fdff, 1321 MB on disk
model: qwen3:1.7b, manifest 8f68893c685c, 1359 MB on disk
trials: 3 rounds, the order of the models turned round each time

Middle value (lowest to highest, number of trials)

bge-m3:567m, texts of 1,300 characters, about 306 tokens
  load, files not in memory, s       11.62 (7.44 to 61.30, 3 trials)
  one warm question, ms              137 (92 to 776, 21 trials)
  batch of 32 texts, s               61.6 (57.3 to 70.3, 3 trials)
  texts per second                   0.52 (0.46 to 0.56, 3 trials)
  tokens per second                  159 (139 to 171, 3 trials)
  CPUs busy in the batch             1.84 (1.74 to 1.84, 3 trials)
  peak memory, MiB                   1265 (1265 to 1266, 3 trials)

qwen2.5:0.5b, 130 tokens in, 128 out
  load, files not in memory, s       2.84 (2.54 to 3.33, 3 trials)
  tokens per second                  19.3 (14.7 to 25.4, 6 trials)
  time to first token, s             0.98 (0.77 to 2.15, 6 trials)
  peak memory, MiB                   481 (479 to 482, 6 trials)

qwen3:0.6b, 111 tokens in, 128 out
  load, files not in memory, s       5.48 (5.17 to 13.18, 3 trials)
  tokens per second                  23.4 (9.7 to 28.4, 6 trials)
  time to first token, s             1.81 (1.16 to 4.50, 6 trials)
  peak memory, MiB                   835 (822 to 848, 6 trials)

llama3.2:1b, 122 tokens in, 128 out
  load, files not in memory, s       6.65 (6.37 to 6.84, 3 trials)
  tokens per second                  10.5 (6.7 to 14.0, 6 trials)
  time to first token, s             2.33 (1.46 to 3.33, 6 trials)
  peak memory, MiB                   1423 (1419 to 1427, 6 trials)

qwen3:1.7b, 111 tokens in, 128 out
  load, files not in memory, s       9.14 (5.91 to 9.51, 3 trials)
  tokens per second                  13.1 (8.6 to 15.7, 6 trials)
  time to first token, s             2.88 (2.34 to 3.65, 6 trials)
  peak memory, MiB                   1637 (1624 to 1650, 6 trials)

What else took CPU during the batches and answers, in CPUs
  other programs on the machine      0.57 (0.10 to 1.64, 27 trials)
  taken by the host (steal)          0.00 (0.00 to 0.00, 27 trials)
  held back by the CPU limit, s      2.17 (0.50 to 25.07, 27 trials)

Raw files (SHA-256)
  trials.csv    d826116a76061dbfbe1df0c1505824f3e6c836d8ca3e7bbb3f51e2b5ec87dc1f

One container with a CPU limit on one shared server. Not the speed of the whole server, and not comparable with
another machine that had more CPUs to use.
```

The test covers what its output lists. Addresses and names of machines are left out of the output.
