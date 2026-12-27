# Reranker gate outcomes, slot release after a timeout, pyproject group and the article's numbers

Compares the commands and code of one article with what it says about them:

- The gate returns the original order and the reason when the reranker is off, unavailable, busy, timed out or erroring
- A model that returns a different set of passages counts as an error
- After a timeout the slot stays held until the computation ends, so a second search is busy and a third is applied
- A switch saved in settings applies to the next search with no restart
- The reranker only reorders the window and the passages after it keep their fused order, and a search always returns k hits
- The train group in the pyproject excerpt holds torch, onnx and transformers, is not the dev group, and torch uses the explicit pytorch-cpu index
- The pinned revision and SHA-256 in the Dockerfile excerpt have the shape of a commit hash and a SHA-256
- The image growth of 1.8 percent, the 72 MB allowance, the size shares, Recall@3 gains and latency ratios agree with the numbers given

The files beside this one are all it runs.

Run it with `python3 test.py`. It takes about 1 minute.
