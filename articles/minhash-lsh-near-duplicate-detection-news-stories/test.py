"""Runs the article's functions on made-up text and compares what they do with what the article says."""
import hashlib
import random
import re
import statistics
import sys
from urllib.parse import parse_qsl, urlencode, urlsplit, urlunsplit

failed = 0


def check(words, ok, seen=""):
    global failed
    failed += not ok
    print(f"{'ok    ' if ok else 'NOT OK'}  {words}" + ("" if ok else f"\n        seen: {seen!r}"))


# The article's code; its list of tracking parameters ends in "...", so this one holds the names it shows.
TRACKING = re.compile(r"^(utm_[a-z]+|gclid|fbclid|mc_cid|mc_eid|msclkid|yclid|igshid|ref|ref_src|source|cmpid|campaign|_hsenc|_hsmi|spm|trk|sc_channel)$", re.I)
WORD = re.compile(r"[a-z0-9][a-z0-9'.+#-]*", re.I)


def normalize_url(url):
    p = urlsplit(url.strip())
    scheme = (p.scheme or "https").lower()
    host = (p.hostname or "").lower().rstrip(".")
    if host.startswith("www."):
        host = host[4:]
    port = p.port
    netloc = host if port in (None, 80, 443) else f"{host}:{port}"
    path = re.sub(r"/{2,}", "/", p.path or "/")
    if len(path) > 1:
        path = path.rstrip("/")
    query = urlencode(sorted((k, v) for k, v in parse_qsl(p.query, keep_blank_values=False) if not TRACKING.match(k)))
    return urlunsplit((scheme, netloc, path, query, ""))


def url_hash(url):
    return hashlib.sha256(normalize_url(url).encode()).hexdigest()[:32]


def content_hash(title, text):
    norm = re.sub(r"\W+", " ", f"{title} {text}".lower()).strip()
    return hashlib.sha256(norm.encode()).hexdigest()[:32]


def shingles(text, k=5):
    w = [x.lower() for x in WORD.findall(text)]
    if len(w) < k:
        return {" ".join(w)} if w else set()
    return {" ".join(w[i : i + k]) for i in range(len(w) - k + 1)}


def jaccard(a, b):
    return len(a & b) / len(a | b)


# MinHash in plain Python: for each permutation the smallest value of (a * h + b) mod p over the shingles.
PRIME = (1 << 61) - 1


def signature(items, count, seed):
    rng = random.Random(seed)
    values = [int.from_bytes(hashlib.sha256(s.encode()).digest()[:8], "big") % PRIME for s in items]
    return [min((a * h + b) % PRIME for h in values) for a, b in ((rng.randrange(1, PRIME), rng.randrange(PRIME)) for _ in range(count))]


def estimate(a, b, count, seed):
    x, y = signature(a, count, seed), signature(b, count, seed)
    return sum(i == j for i, j in zip(x, y)) / count


print(f"Python {sys.version.split()[0]}\n")

page = "https://example.com/news/release"
check("tracking parameters, www., a trailing slash and the fragment don't change the URL hash",
      len({url_hash(u) for u in (page, page + "?utm_source=rss", "https://www.example.com/news/release/", page + "/?gclid=1#top")}) == 1)
check("?b=2&a=1 and ?a=1&b=2 hash the same, and another value doesn't",
      url_hash(page + "?b=2&a=1") == url_hash(page + "?a=1&b=2") != url_hash(page + "?a=1&b=3"))
check("the hash is 32 hex characters", re.fullmatch(r"[0-9a-f]{32}", url_hash(page)) is not None, url_hash(page))
check("punctuation, case and spaces don't change the content hash",
      content_hash("A new release", "It is out, today.") == content_hash("a NEW  release!", "it is out - today"))
check("one extra word changes the content hash", content_hash("A new release", "It is out") != content_hash("A new release", "It is out now"))

rng = random.Random(7)
vocabulary = [f"word{i}" for i in range(4000)]
text = rng.sample(vocabulary, 200)
edited = text[:100] + ["changed"] + text[101:]
one, two = shingles(" ".join(text)), shingles(" ".join(edited))
check("one changed word changes the five shingles that contain it", len(one - two) == len(two - one) == 5, (len(one - two), len(two - one)))
exact = jaccard(one, two)
check("a 200-word copy with one edited word stays above the 0.80 line", exact >= 0.8, exact)
other = jaccard(one, shingles(" ".join(rng.sample(text, 200))))
check("the same 200 words in another order share almost no shingles", other < 0.05, other)
print(f"        exact Jaccard: {exact:.3f} for the copy, {other:.3f} for the shuffled text\n")

# Many seeds instead of one: how far the estimate is from the exact value.
heavier = text[:]
for i in range(20, 200, 40):
    heavier[i] = f"changed{i}"
three = shingles(" ".join(heavier))
truth = jaccard(one, three)
errors = {n: statistics.mean(abs(estimate(one, three, n, seed) - truth) for seed in range(40)) for n in (16, 64, 256)}
check("the estimate from 64 permutations is close to the exact Jaccard (0.10 at most, on average)", errors[64] <= 0.10, errors)
check("more permutations give a tighter estimate", errors[16] > errors[64] > errors[256], errors)
print("        exact Jaccard " + f"{truth:.3f}; average error over 40 seeds: " + ", ".join(f"{e:.3f} with {n}" for n, e in errors.items()))

first, second = signature(one, 64, 7), signature(one, 64, 8)
check("two signatures are comparable only when they were made with the same permutations",
      signature(one, 64, 7) == first and sum(a == b for a, b in zip(first, second)) == 0)

print("\nNot tested here: the datasketch library, embeddings, and the article's figures from its own feeds.")
sys.exit(1 if failed else 0)
