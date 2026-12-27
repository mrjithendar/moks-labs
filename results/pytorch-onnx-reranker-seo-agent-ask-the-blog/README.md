# Reranker gate outcomes, slot release after a timeout, pyproject group and the article's numbers

**37 checks passed** in run 1.

| | |
| --- | --- |
| Article | [How I Added PyTorch to My SEO Agent Without Shipping PyTorch](https://jithendar.com/blog/pytorch-onnx-reranker-seo-agent-ask-the-blog) |
| Test | [its files, as they ran](https://github.com/mrjithendar/moks-labs/tree/2a8875a45326/articles/pytorch-onnx-reranker-seo-agent-ask-the-blog) |
| Finished | 2026-12-27 06:13:22 UTC |
| Ran on | Ubuntu 24.04 |
| Took | 1.0 s |
| Tools | python3 3.12.3 |

## Command and output

```text
$ python3 test.py
python 3.12.3
ok: switched off: original order returned, reason off
ok: model not loadable: original order, reason unavailable
ok: model raises: original order, reason error
ok: slot is freed after an exception in the model
ok: model returns a different set of passages: counted as an error
ok: working model: applied, model order
ok: no hits: applied with nothing to do
ok: timeout: the fused order
ok: after a timeout the work still runs and keeps its slot
ok: busy: model skipped, fused order
ok: slot freed when the computation ends
ok: applied after the slot is free: the model order
ok: outcome counter sees timeout, busy, applied
ok: a switch changed in settings applies to the next search
ok: window of 4: reordered head, then fused order, k=6 hits
ok: reranking never adds or drops passages
ok: train group holds torch, onnx and transformers
ok: dev group has no torch
ok: no default-groups key, so only dev is the default
ok: torch is taken from the pytorch-cpu index
ok: the pytorch-cpu index is explicit
ok: torch is pinned to 2.15.0
ok: RERANKER_REV is a full commit hash starting with 233902d
ok: RERANKER_SHA256 has the shape of a SHA-256
ok: image grew by 1.8 percent
ok: a 15 percent gate leaves about 72 MB of room
ok: fp32 gzip is 116 percent of the 72 MB allowance
ok: int8 gzip is 25 percent of the allowance
ok: model.onnx of 23,200,716 bytes is 23.2 MB
ok: 959 pairs over 95 questions is about 10 each
ok: Recall@3 percentages are k/84 for 76, 80, 72, 74, 79
ok: +4.7 points is 4 more questions out of 84
ok: gain at the 0.66 floor is +2.4, under the +3 rule
ok: gain on Linux ARM is +3.5
ok: ARM runner is 3 times (reranked) and 5 times (plain) slower than the laptop
ok: 2,875 ms is about seven times the 400 ms limit
ok: window of 6 takes a third of the time for a quarter of the gain
all checks passed
```

The test covers what its output lists. Addresses and names of machines are left out of the output.
