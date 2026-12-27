import asyncio
import sys
import time
import tomllib
from dataclasses import dataclass
from types import SimpleNamespace
from typing import Any

FAILS = []


def check(ok, msg, seen=''):
    print(('ok' if ok else 'NOT OK') + ': ' + msg + ('' if ok else ' -- saw: ' + str(seen)))
    if not ok:
        FAILS.append(msg)


print('python', sys.version.split()[0])

# ---- stand-ins for parts of the app the article does not show ----
@dataclass
class Hit:
    anchor: str
    article: str


def to_hit(x):
    return x


def diversify(fused, k, max_per):
    out, counts = [], {}
    for c in fused:
        if counts.get(c.article, 0) >= max_per:
            continue
        counts[c.article] = counts.get(c.article, 0) + 1
        out.append(c)
    return out[:k]


CALLS = []


class _Counter:
    def labels(self, outcome):
        self._o = outcome
        return self

    def inc(self):
        CALLS.append(self._o)


metrics = SimpleNamespace(RAG_RERANK=_Counter())


# ---- the article's ranked_hits, copied as it stands ----
async def ranked_hits(fused: list, cfg, k: int, query: str, reranker: Any = None) -> list:
    """The final top k."""
    if reranker is None or not reranker.enabled:
        return [to_hit(x) for x in diversify(fused, k, cfg.max_per_article)]
    pool = [to_hit(x) for x in diversify(fused, max(cfg.candidates, k), cfg.max_per_article)]
    n = reranker.window(cfg.candidates)
    head, outcome = await reranker.rerank(query, pool[:n])
    metrics.RAG_RERANK.labels(outcome).inc()
    return (head + pool[n:])[:k]


# ---- the gate: the article's rerank() copied as it stands; the rest of the class is my stand-in ----
class RerankGate:
    def __init__(self, settings, model, load_fails=False):
        self.settings = settings
        self.model = model
        self.load_fails = load_fails
        self.running = 0

    @property
    def enabled(self):
        return bool(self.settings.rag_reranker_enabled)

    def window(self, n):
        c = int(self.settings.rag_reranker_candidates or 0)
        return min(n, c) if c > 0 else n

    async def load(self):
        return None if self.load_fails else self.model

    def _done(self, t, started):
        # stand-in: the article says the task's done-callback releases the slot
        self.running -= 1
        if not t.cancelled():
            t.exception()

    async def rerank(self, query: str, hits: list[Any]) -> tuple[list[Any], str]:
        """(all of `hits` in the model's order, "applied"), or (`hits` unchanged, why not: off | unavailable | busy |
        timeout | error)."""
        if not self.enabled:
            return hits, "off"
        if not hits:
            return hits, "applied"
        model = await self.load()
        if model is None:
            return hits, "unavailable"
        limit = int(getattr(self.settings, "rag_reranker_max_concurrent", 0) or 0)
        if limit > 0 and self.running >= limit:
            return hits, "busy"
        self.running += 1
        started = time.monotonic()
        task = asyncio.ensure_future(model.rerank(query, hits, len(hits)))
        task.add_done_callback(lambda t: self._done(t, started))
        timeout_ms = int(getattr(self.settings, "rag_reranker_timeout_ms", 0) or 0)
        try:
            out = await asyncio.wait_for(asyncio.shield(task), timeout_ms / 1000 if timeout_ms > 0 else None)
        except TimeoutError:
            return hits, "timeout"
        except Exception:
            return hits, "error"
        if sorted(map(id, out)) != sorted(map(id, hits)):  # the same passages, only reordered
            return hits, "error"
        return list(out), "applied"


class Reverse:
    def __init__(self, hold=None):
        self.hold = hold

    async def rerank(self, q, hits, n):
        if self.hold is not None:
            await self.hold.wait()
        return list(reversed(hits))


class Boom:
    async def rerank(self, q, hits, n):
        raise RuntimeError('boom')


class Other:
    async def rerank(self, q, hits, n):
        return hits[:-1]


def make(model, load_fails=False, **kw):
    s = SimpleNamespace(rag_reranker_enabled=True, rag_reranker_candidates=0,
                        rag_reranker_max_concurrent=0, rag_reranker_timeout_ms=0)
    for k, v in kw.items():
        setattr(s, k, v)
    return RerankGate(s, model, load_fails), s


def cands(n):
    return [Hit('s%d' % i, 'a%d' % i) for i in range(n)]


CFG = SimpleNamespace(candidates=20, max_per_article=3)


def anchors(hs):
    return [h.anchor for h in hs]


async def outcome_of(gate, hits=None):
    hits = cands(5) if hits is None else hits
    out, why = await gate.rerank('q', hits)
    return hits, out, why


async def main():
    # every non-applied exit returns the same passages in the same order, with its reason
    gate, s = make(Reverse(), rag_reranker_enabled=False)
    h, out, why = await outcome_of(gate)
    check(why == 'off' and out is h, 'switched off: original order returned, reason off', (why, anchors(out)))

    gate, _ = make(Reverse(), load_fails=True)
    h, out, why = await outcome_of(gate)
    check(why == 'unavailable' and out is h, 'model not loadable: original order, reason unavailable', why)

    gate, _ = make(Boom())
    h, out, why = await outcome_of(gate)
    check(why == 'error' and out is h, 'model raises: original order, reason error', why)
    check(gate.running == 0, 'slot is freed after an exception in the model', gate.running)

    gate, _ = make(Other())
    h, out, why = await outcome_of(gate)
    check(why == 'error' and out is h, 'model returns a different set of passages: counted as an error', why)

    gate, _ = make(Reverse())
    h, out, why = await outcome_of(gate)
    check(why == 'applied' and anchors(out) == ['s4', 's3', 's2', 's1', 's0'], 'working model: applied, model order', (why, anchors(out)))
    _, out, why = await gate.rerank('q', [])
    check(why == 'applied' and out == [], 'no hits: applied with nothing to do', why)

    # timeline from the article: one slot, 20 ms limit
    hold = asyncio.Event()
    gate, _ = make(Reverse(hold=hold), rag_reranker_timeout_ms=20, rag_reranker_max_concurrent=1)
    del CALLS[:]
    out = await ranked_hits(cands(10), CFG, 4, 'q', gate)
    check(anchors(out) == ['s0', 's1', 's2', 's3'], 'timeout: the fused order', anchors(out))
    check(gate.running == 1, 'after a timeout the work still runs and keeps its slot', gate.running)
    out = await ranked_hits(cands(10), CFG, 4, 'q', gate)
    check(anchors(out) == ['s0', 's1', 's2', 's3'], 'busy: model skipped, fused order', anchors(out))
    hold.set()
    await asyncio.sleep(0.05)
    check(gate.running == 0, 'slot freed when the computation ends', gate.running)
    out = await ranked_hits(cands(10), CFG, 4, 'q', gate)
    check(out[0].anchor == 's9', 'applied after the slot is free: the model order', anchors(out))
    check(CALLS == ['timeout', 'busy', 'applied'], 'outcome counter sees timeout, busy, applied', CALLS)

    # settings are read on every search (live switch)
    gate, s = make(Reverse())
    first = await ranked_hits(cands(10), CFG, 3, 'q', gate)
    s.rag_reranker_enabled = False
    second = await ranked_hits(cands(10), CFG, 3, 'q', gate)
    s.rag_reranker_enabled = True
    third = await ranked_hits(cands(10), CFG, 3, 'q', gate)
    check(anchors(first) == ['s9', 's8', 's7'] and anchors(second) == ['s0', 's1', 's2'] and anchors(third) == ['s9', 's8', 's7'],
          'a switch changed in settings applies to the next search', (anchors(first), anchors(second), anchors(third)))

    # window: reranked head, then the rest in fused order, always k hits
    gate, _ = make(Reverse(), rag_reranker_candidates=4)
    out = await ranked_hits(cands(10), CFG, 6, 'q', gate)
    check(anchors(out) == ['s3', 's2', 's1', 's0', 's4', 's5'], 'window of 4: reordered head, then fused order, k=6 hits', anchors(out))
    gate, _ = make(Reverse())
    out = await ranked_hits(cands(2), CFG, 6, 'q', gate)
    check(sorted(anchors(out)) == ['s0', 's1'], 'reranking never adds or drops passages', anchors(out))


asyncio.run(main())

# ---- the pyproject excerpt ----
PYPROJECT = '''
[dependency-groups]
dev = [
  "pytest==9.2.0",
]
train = [
  "torch==2.15.0",
  "onnx==1.23.2",
  "transformers==5.22.2",
]

[tool.uv.sources]
torch = [{ index = "pytorch-cpu" }]

[[tool.uv.index]]
name = "pytorch-cpu"
explicit = true
'''
# (the index url line of the article is left out: no links in this test)
py = tomllib.loads(PYPROJECT)
groups = py['dependency-groups']
check(sorted(d.split('==')[0] for d in groups['train']) == ['onnx', 'torch', 'transformers'], 'train group holds torch, onnx and transformers', groups['train'])
check('torch' not in ' '.join(groups['dev']).lower(), 'dev group has no torch')
check('default-groups' not in py.get('tool', {}).get('uv', {}), 'no default-groups key, so only dev is the default')
check(py['tool']['uv']['sources']['torch'] == [{'index': 'pytorch-cpu'}], 'torch is taken from the pytorch-cpu index')
check(py['tool']['uv']['index'][0]['explicit'] is True and py['tool']['uv']['index'][0]['name'] == 'pytorch-cpu', 'the pytorch-cpu index is explicit')
check(dict(d.split('==') for d in groups['train'])['torch'] == '2.15.0', 'torch is pinned to 2.15.0')

# ---- Dockerfile arguments ----
REV = '233902d25c440f23af6f7d6e94d2946bac0bee0a'
SHA = '3573b6b9593cb2f75987a31815d409ca3dd8808629118fd20451bb1a5d90cec7'
check(REV.startswith('233902d') and len(REV) == 40 and all(c in '0123456789abcdef' for c in REV), 'RERANKER_REV is a full commit hash starting with 233902d', REV)
check(len(SHA) == 64 and all(c in '0123456789abcdef' for c in SHA), 'RERANKER_SHA256 has the shape of a SHA-256', SHA)

# ---- arithmetic in the article ----
new, base = 489598087, 480937987
growth = (new / base - 1) * 100
check(round(growth, 1) == 1.8, 'image grew by 1.8 percent', growth)
allow = base * 0.15 / 1e6
check(71 <= allow <= 73, 'a 15 percent gate leaves about 72 MB of room', allow)
check(round(83.2 / 72 * 100) == 116, 'fp32 gzip is 116 percent of the 72 MB allowance', 83.2 / 72 * 100)
check(round(18.1 / 72 * 100) == 25, 'int8 gzip is 25 percent of the allowance', 18.1 / 72 * 100)
check(round(23200716 / 1e6, 1) == 23.2, 'model.onnx of 23,200,716 bytes is 23.2 MB')
check(round(959 / 95) == 10, '959 pairs over 95 questions is about 10 each', 959 / 95)
rc = lambda n: round(n / 84 * 100, 1)
check((rc(76), rc(80), rc(72), rc(74), rc(79)) == (90.5, 95.2, 85.7, 88.1, 94.0), 'Recall@3 percentages are k/84 for 76, 80, 72, 74, 79', (rc(76), rc(80), rc(72), rc(74), rc(79)))
check(80 - 76 == 4, '+4.7 points is 4 more questions out of 84')
check(round(88.1 - 85.7, 1) == 2.4 and 2.4 < 3, 'gain at the 0.66 floor is +2.4, under the +3 rule')
check(round(94.0 - 90.5, 1) == 3.5, 'gain on Linux ARM is +3.5')
check(round(1685 / 559, 1) == 3.0 and round(50 / 10) == 5, 'ARM runner is 3 times (reranked) and 5 times (plain) slower than the laptop')
check(round(2875 / 400, 1) == 7.2, '2,875 ms is about seven times the 400 ms limit', 2875 / 400)
check(round(108 / 349, 2) < 0.34 and round((91.7 - 90.5) / (95.2 - 90.5), 2) <= 0.26, 'window of 6 takes a third of the time for a quarter of the gain')

print('FAILED: %d' % len(FAILS) if FAILS else 'all checks passed')
sys.exit(1 if FAILS else 0)
