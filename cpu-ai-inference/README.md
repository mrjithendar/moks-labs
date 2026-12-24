# How fast are bge-m3 and small language models on two shared vCPUs?

**Status:** run on 2026-12-24, see [the results](results/2026-12-24/report.txt). The files in `made-up/` are invented and only
check the report program.

**Question:** what do embeddings and a small language model deliver on a K3s node without a GPU, when their container may
use two CPUs?

**What would count against it being usable:** more than a second for one warm question to bge-m3, or fewer than five
tokens a second from every language model.

## Results

One run on 2026-12-24, on the lab desktop: two vCPUs of an AMD EPYC server. The middle value, with the lowest and the highest.

| Model | Load, s | Speed | First answer | Peak memory, MiB |
| --- | --- | --- | --- | --- |
| `bge-m3:567m` | 4.43 (4.20 to 5.26, 3 trials) | 0.75 texts/s (0.71 to 0.75, 3 trials) | 114 ms for a question (82 to 250, 21 trials) | 1265 |
| `qwen2.5:0.5b` | 1.72 (1.41 to 2.16, 3 trials) | 30.9 tokens/s (17.7 to 37.1, 6 trials) | 0.89 s to the first token (0.71 to 1.68, 6 trials) | 481 |
| `qwen3:0.6b` | 2.56 (1.90 to 4.24, 3 trials) | 34.6 tokens/s (29.2 to 47.4, 6 trials) | 0.75 s (0.68 to 0.81, 6 trials) | 835 |
| `llama3.2:1b` | 3.85 (3.82 to 4.83, 3 trials) | 18.9 tokens/s (15.9 to 20.2, 6 trials) | 1.43 s (1.17 to 1.72, 6 trials) | 1423 |
| `qwen3:1.7b` | 4.04 (3.91 to 8.00, 3 trials) | 20.7 tokens/s (14.6 to 23.0, 6 trials) | 1.92 s (1.83 to 2.37, 6 trials) | 1637 |

Neither outcome that would count against it was seen. Other programs on the server used about one CPU meanwhile (0.38 to 1.86),
which is part of the spread. `qwen3:0.6b` and `qwen2.5:0.5b` overlap, and so do `qwen3:1.7b` and `llama3.2:1b`, so this run doesn't
say which of each pair is faster.

## Method

`test.py` starts an Ollama of its own for one model at a time and talks to it over its API. Five models, three rounds. The
order of the models is turned round in the second round, so that a busy quarter of an hour doesn't hit the same model twice.

| Model | In each round |
| --- | --- |
| `bge-m3:567m` | one load; one text to warm up; 7 questions, one by one; one batch of 32 texts of 1,300 characters |
| `qwen2.5:0.5b`, `qwen3:0.6b`, `llama3.2:1b`, `qwen3:1.7b` | one load; one answer to warm up; 2 answers of exactly 128 tokens |

- **The same everywhere:** Ollama 0.40.16, a context of 2,048 tokens, one request at a time, temperature 0, and as many
  threads as the CPU limit allows. These are not Ollama's defaults: on its own it would start a thread for each of the
  server's CPUs, and the limit would then hold them back.
- **A load** starts with the model's files taken out of the page cache. `disk_mib` shows whether they were read again.
- **Each prompt starts with another word,** because Ollama keeps the start of the prompt before and would skip reading it.
- **The weights are fixed:** the test stops when a model's manifest is not the one named in `test.py`.
- **It stops before it starts** when the largest model may not fit in the free memory.

The lab desktop is a container on a Contabo Cloud VPS 6 (6 vCPUs, 12 GB) with a limit of 2 CPUs and 4 GiB, which it shares
with the desktop's own programs. The site's pods run on the same server. So each trial also notes the CPU that others
used, what the host took (steal) and how long the limit held the container back.

## Raw files

`trials.csv` has one row for each trial.

| Column | What |
| --- | --- |
| `what` | `load`, `query` (one question), `batch` (32 texts) or `answer` |
| `seconds` | the time of the request; for a load, the time that Ollama reports |
| `tokens_in`, `tokens_out` | as Ollama counts them |
| `first_token_s` | from the request to the first word, or to the first thought of a thinking model |
| `tokens_per_s` | the speed of writing, from Ollama's own count and time |
| `own_cpu_s`, `other_cpu_s`, `steal_s` | CPU seconds of this Ollama, of everything else on the server, and taken by the host |
| `throttled_s` | how long the limit held back the container's CPUs, added up |
| `memory_mib` | the most memory the model's process had so far, weights included |
| `disk_mib` | read from the disk in the trial |

## Not tested

The speed of the whole server: six vCPUs without a limit would be faster. Arm, a GPU, several requests at once, long
prompts, other quantizations, and whether the answers are any good. `llama3.2:3b` and `qwen3:4b` are left out, because they
may not fit in the desktop's 4 GiB next to its other programs. The figures of the Hetzner server in the article come from
another machine with four CPUs and must not be compared one to one.

## Repeat it

It needs Python 3.10 or newer, Ollama 0.40.16 and the five models (4.8 GB) in the folder that `MOKS_LAB_MODELS` names. On the
lab desktop, `/var/lib/desktop/lab-models` has both. No account, key or network.

```bash
python3 test.py run out         # 7 and a half minutes on two CPUs
python3 test.py recompute out   # the report, from the raw file
```

## Changes

- 2026-12-24: first version, before any run.
- 2026-12-24: the first run, with its raw file. The time that it takes is now a measured one.
