# A small PyTorch reranking service

Code for [How I Added a PyTorch Cross-Encoder Reranker to MOKS, My AI SRE Agent](https://jithendar.com/blog/pytorch-rag-reranking-moks-sre-agent).
Search finds passages, a cross-encoder scores each one against the question, and the best come first. When the service is slow,
full or wrong, search keeps its own order.

| File | What it holds |
| --- | --- |
| `app.py` | The web service: `/rerank`, `/healthz`, `/readyz`, a bearer token, no logging of questions or passages |
| `engine.py` | The model, the deadline between batches, and the `Gate` that limits how much work is accepted |
| `schemas.py` | The request and the answer, with hard limits |
| `client.py` | What the caller uses: any answer that isn't clean leaves the old order, and five failures pause the calls |
| `rank.py` | Which passages get the model's time, and the rules that the model can't override |
| `fetch_model.py`, `model.lock.json` | The model at one revision, every file checked against its SHA-256 at build time |
| `benchmark.py` | Speed and memory on your own machine |
| `tests/` | `test_rank.py` and `test_engine.py` need no model and no web framework |

## Try it

```bash
pip install -r requirements-test.txt
python -m pytest tests -q

docker build -t reranker:dev .
docker run --rm -p 8090:8090 -e RERANKER_TOKEN=dev -e RERANKER_METRICS_PORT=0 --read-only --tmpfs /tmp reranker:dev

curl -s localhost:8090/rerank -H 'Authorization: Bearer dev' -H 'Content-Type: application/json' -d '{
  "request_id": "try-1", "query": "why does my pod keep restarting", "limit": 2,
  "candidates": [{"id": "a", "text": "A Service gives pods one address."},
                 {"id": "b", "text": "CrashLoopBackOff means that a container keeps exiting."}]}'
```

`b` should come first. A score orders one list. It isn't a probability, and it doesn't show that a passage is right.

## Before you use it

- Give it a real token, keep it inside the cluster, and allow it no outgoing traffic: the model is in the image.
- `OPEN_SECONDS`, the limits and the thread count are starting values. Measure with `benchmark.py` first.
- The model is Apache 2.0, from [Hugging Face](https://huggingface.co/cross-encoder/ms-marco-MiniLM-L6-v2). The code here is MIT.
- `rank.py` is a shortened version of the search service's own code. The other files are the service's, with its settings and
  metrics taken out of `client.py`.
