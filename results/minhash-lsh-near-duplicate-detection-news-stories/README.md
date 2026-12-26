# Near-duplicate news: URL hashes, shingles and a MinHash estimate

**11 checks passed** in run 1.

| | |
| --- | --- |
| Article | [MinHash LSH near-duplicate detection for news: URL hashes, MinHash, then embeddings](https://jithendar.com/blog/minhash-lsh-near-duplicate-detection-news-stories) |
| Test | [its files, as they ran](https://github.com/mrjithendar/moks-labs/tree/ed4785203aab/articles/minhash-lsh-near-duplicate-detection-news-stories) |
| Finished | 2026-12-25 19:25:38 UTC |
| Ran on | Ubuntu 24.04 |
| Took | 2.0 s |
| Tools | python3 3.12.3 |

## Command and output

```text
$ python3 test.py
Python 3.12.3

ok      tracking parameters, www., a trailing slash and the fragment don't change the URL hash
ok      ?b=2&a=1 and ?a=1&b=2 hash the same, and another value doesn't
ok      the hash is 32 hex characters
ok      punctuation, case and spaces don't change the content hash
ok      one extra word changes the content hash
ok      one changed word changes the five shingles that contain it
ok      a 200-word copy with one edited word stays above the 0.80 line
ok      the same 200 words in another order share almost no shingles
        exact Jaccard: 0.950 for the copy, 0.000 for the shuffled text

ok      the estimate from 64 permutations is close to the exact Jaccard (0.10 at most, on average)
ok      more permutations give a tighter estimate
        exact Jaccard 0.774; average error over 40 seeds: 0.096 with 16, 0.049 with 64, 0.022 with 256
ok      two signatures are comparable only when they were made with the same permutations

Not tested here: the datasketch library, embeddings, and the article's figures from its own feeds.
```

The test covers what its output lists. Addresses and names of machines are left out of the output.
