# Reranker gate outcomes, slot release after a timeout, pyproject group and the article's numbers

Compares the commands and code of one article with what it says about them:

- The gate returns the original order and the reason when the reranker is off, unavailable, busy, timed out or erroring
- A model that returns a different set of passages counts as an error
- After a timeout the slot stays held until the computation ends, so the next search is busy and a later one is applied
- A switch changed in settings applies to the next search with no restart
- The reranker only reorders the window, the rest keeps the fused order, and a search returns k hits
- The train group holds torch, onnx and transformers, and torch uses the explicit pytorch-cpu index
- The image growth of 1.8 percent, the 72 MB allowance, the Recall@3 gains and the latency ratios agree with the numbers given

The files beside this one are all it runs.

Run it with `python3 test.py`. It takes about 1 minute.
