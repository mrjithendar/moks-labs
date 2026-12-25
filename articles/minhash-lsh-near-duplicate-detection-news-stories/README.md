# Near-duplicate news: URL hashes, shingles and a MinHash estimate

A small test for the article [MinHash LSH near-duplicate detection for news](https://jithendar.com/blog/minhash-lsh-near-duplicate-detection-news-stories).

It runs the article's own functions for canonical URLs, content hashes and shingles on made-up text. Then it estimates the
Jaccard similarity with MinHash and compares the estimate with the exact value.

It doesn't test:

- the datasketch library: the MinHash here is a few lines of Python with the same idea
- embeddings, which need a model
- the figures the article gives for its own news feeds

Run it with `python3 test.py`. The files beside this one are all it runs.
