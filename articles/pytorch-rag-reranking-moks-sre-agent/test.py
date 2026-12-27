import os, sys, math, re, threading, time, concurrent.futures, platform
from types import SimpleNamespace
from typing import Any, Callable

print('python', platform.python_version())
FAILS = []


def check(name, cond, seen=''):
    if cond:
        print('ok', name)
    else:
        print('NOT OK', name, '| seen:', seen)
        FAILS.append(name)


# ---------- reranker/schemas.py (verbatim) ----------
MAX_CANDIDATES = 50
MAX_QUERY_CHARS = 2000
MAX_PASSAGE_CHARS = 8000
MAX_ID_CHARS = 64


def limit(name: str, ceiling: int) -> int:
    return min(int(os.environ.get(name, ceiling)), ceiling)


os.environ.pop('T_LIMIT', None)
check('limit: unset keeps the ceiling', limit('T_LIMIT', MAX_CANDIDATES) == 50)
os.environ['T_LIMIT'] = '30'
check('limit: a setting below the ceiling lowers it', limit('T_LIMIT', MAX_CANDIDATES) == 30)
os.environ['T_LIMIT'] = '500'
check('limit: a setting above the ceiling cannot raise it', limit('T_LIMIT', MAX_CANDIDATES) == 50, limit('T_LIMIT', MAX_CANDIDATES))

# ---------- identifiers (verbatim; IDENTIFIER regex is NOT shown in the article, so this one is made up) ----------
IDENTIFIER = re.compile(r'\b(?:[A-Z][a-z]+[A-Z]\w*|\w*_\w*|[A-Za-z]*\d\w*)\b')


def identifiers(query: str) -> list[str]:
    return list(dict.fromkeys(m.group(0) for m in IDENTIFIER.finditer(query) if len(m.group(0)) >= 4))


q = 'Why are checkout pods failing to access S3?'
check('identifiers: S3 is too short, nothing protected', identifiers(q) == [], identifiers(q))
q2 = 'ERR_PAY_4071 and FailOnSharedResource then ERR_PAY_4071 again, S3'
check('identifiers: long ones kept, duplicates removed, order kept', identifiers(q2) == ['ERR_PAY_4071', 'FailOnSharedResource'], identifiers(q2))

# ---------- _prepare (verbatim) ----------
RERANK_PER_DOCUMENT = 4  # the article says at most 4 chunks from any one document


def _prepare(scored: list, limit: int) -> tuple[list, list]:
    """The best-ranked passages worth a model's time: no exact repeats, and no one document filling the window."""
    window, rest, per_doc, seen = [], [], {}, set()
    for row in scored:
        c, d = row[3], row[4]
        fits = len(window) < limit and per_doc.get(d.id, 0) < RERANK_PER_DOCUMENT and (not c.text_hash or c.text_hash not in seen)
        (window if fits else rest).append(row)
        if fits:
            per_doc[d.id] = per_doc.get(d.id, 0) + 1
            seen.add(c.text_hash)
    return window, rest


def row(id, signals=(), status='active', doc=None, text_hash=None):
    return (0, list(signals), id, SimpleNamespace(text_hash=text_hash), SimpleNamespace(id=doc or id), 0, status)


rows = [row('d1c%d' % i, doc='d1', text_hash='h1%d' % i) for i in range(6)]
w, r = _prepare(rows, 30)
check('_prepare: at most 4 chunks per document', [x[2] for x in w] == ['d1c0', 'd1c1', 'd1c2', 'd1c3'] and [x[2] for x in r] == ['d1c4', 'd1c5'], ([x[2] for x in w], [x[2] for x in r]))
rows = [row('a', doc='d1', text_hash='same'), row('b', doc='d2', text_hash='same'), row('c', doc='d3', text_hash='other')]
w, r = _prepare(rows, 30)
check('_prepare: identical text is not sent twice', [x[2] for x in w] == ['a', 'c'] and [x[2] for x in r] == ['b'], ([x[2] for x in w], [x[2] for x in r]))
rows = [row('p%d' % i, text_hash='t%d' % i) for i in range(40)]
w, r = _prepare(rows, 30)
check('_prepare: window of 30, remaining rows keep their order', len(w) == 30 and [x[2] for x in r] == ['p%d' % i for i in range(30, 40)], (len(w), len(r)))


# ---------- _apply_reranker ordering lines (verbatim, wrapped in a function) ----------
def order(scored, window, rest, got):
    before = {r[2]: i for i, r in enumerate(scored)}
    ordered = sorted(window, key=lambda r: (-got.scores[r[2]], before[r[2]]))
    pinned = sorted([r for r in ordered if "exact_identifier" in r[1]], key=lambda r: before[r[2]])
    held = [r for r in ordered if "exact_identifier" not in r[1]]
    final = pinned + [r for r in held if r[6] not in ("superseded", "deprecated")] + [r for r in held if r[6] in ("superseded", "deprecated")] + rest
    return final


A = row('A', ['exact_identifier']); B = row('B'); C = row('C', status='superseded'); D = row('D')
E = row('E', ['exact_identifier']); F = row('F', status='deprecated'); R1 = row('R1')
window = [A, B, C, D, E, F]
scored = window + [R1]
got = SimpleNamespace(scores={'A': 0, 'B': 1, 'C': 9, 'D': 5, 'E': 10, 'F': 8})
ids = [x[2] for x in order(scored, window, [R1], got)]
check('ordering: pinned first in original order, then current by score, then superseded/deprecated, then the rest', ids == ['A', 'E', 'D', 'B', 'C', 'F', 'R1'], ids)
got = SimpleNamespace(scores={'A': 0, 'B': 1, 'C': 1, 'D': 1, 'E': 0, 'F': 1})
ids = [x[2] for x in order(scored, window, [R1], got)]
check('ordering: ties fall back to the previous order', ids == ['A', 'E', 'B', 'D', 'C', 'F', 'R1'], ids)


# ---------- _parse (verbatim, in a class that has model and revision) ----------
class Client:
    model = 'm'
    revision = 'r1'

    def _parse(self, body: Any, sent: list[str]) -> dict[str, float] | str:
        """Anything unexpected is refused whole: a partial ranking cannot be told from a wrong one."""
        if not isinstance(body, dict) or not isinstance(body.get("results"), list) or not isinstance(body.get("model"), dict):
            return "invalid_output"
        if body["model"].get("id") != self.model or body["model"].get("revision") != self.revision:
            return "model_mismatch"
        scores: dict[str, float] = {}
        for row in body["results"]:
            if not isinstance(row, dict) or set(row) != {"id", "score"}:
                return "invalid_output"
            cid, score = row["id"], row["score"]
            if cid in scores or cid not in sent or isinstance(score, bool) or not isinstance(score, (int, float)) or not math.isfinite(score):
                return "invalid_output"
            scores[cid] = float(score)
        return scores if set(scores) == set(sent) else "invalid_output"


def body(results, rev='r1', mid='m'):
    return {'results': results, 'model': {'id': mid, 'revision': rev}}


cl = Client()
sent = ['a', 'b']
good = [{'id': 'a', 'score': 1.5}, {'id': 'b', 'score': -2}]
check('_parse: a complete answer is accepted', cl._parse(body(good), sent) == {'a': 1.5, 'b': -2.0})
cases = {
    'a missing id': body(good[:1]),
    'an extra id': body(good + [{'id': 'c', 'score': 1}]),
    'a duplicate id': body(good + [{'id': 'a', 'score': 1}]),
    'a NaN score': body([{'id': 'a', 'score': float('nan')}, good[1]]),
    'an infinite score': body([{'id': 'a', 'score': float('inf')}, good[1]]),
    'a boolean score': body([{'id': 'a', 'score': True}, good[1]]),
    'an extra key in a row': body([{'id': 'a', 'score': 1, 'text': 'x'}, good[1]]),
    'a non-dict body': [1, 2],
}
for name, b in cases.items():
    got_ = cl._parse(b, sent)
    check('_parse: refuses the whole answer on ' + name, got_ == 'invalid_output', got_)
got_ = cl._parse(body(good, rev='r2'), sent)
check('_parse: a different model revision is model_mismatch', got_ == 'model_mismatch', got_)


# ---------- circuit breaker _failed (verbatim) ----------
FAILURES_TO_OPEN = 5   # article: after 5 consecutive failures
OPEN_SECONDS = 30      # article: for 30 seconds


class Outcome:
    def __init__(self, reason):
        self.reason = reason


class Breaker:
    def __init__(self, clock):
        self._failures = 0
        self._open_until = 0.0
        self._clock = clock
        self.counted = []

    def _count(self, reason):
        self.counted.append(reason)

    def _failed(self, reason: str, seconds: float = OPEN_SECONDS) -> Outcome:
        self._failures += 1
        if self._failures >= FAILURES_TO_OPEN:
            self._open_until = self._clock() + seconds
        self._count(reason)
        return Outcome(reason=reason)


now = [100.0]
br = Breaker(lambda: now[0])
for i in range(4):
    o = br._failed('timeout')
check('breaker: four failures do not open the circuit', br._open_until == 0.0 and o.reason == 'timeout', br._open_until)
br._failed('overload')
check('breaker: the fifth failure opens it for 30 seconds', br._open_until == 130.0, br._open_until)
now[0] = 131.0
br._failed('timeout')
check('breaker: one more failure after the window reopens it straight away', br._open_until == 161.0, br._open_until)


# ---------- capacity gate submit (verbatim) ----------
class Overloaded(Exception):
    pass


class Gate:
    def __init__(self, concurrency, queue):
        self._lock = threading.Lock()
        self._closed = False
        self._held = 0
        self.capacity = concurrency + queue
        self._pool = concurrent.futures.ThreadPoolExecutor(max_workers=concurrency)

    def _release(self):
        with self._lock:
            self._held -= 1

    def submit(self, fn: Callable[[float], Any]) -> concurrent.futures.Future:
        """`fn` receives how long the work waited in the queue."""
        with self._lock:
            if self._closed or self._held >= self.capacity:
                raise Overloaded()
            self._held += 1
        queued_at = time.monotonic()
        try:
            future = self._pool.submit(lambda: fn(time.monotonic() - queued_at))
        except RuntimeError:
            self._release()
            raise Overloaded() from None
        future.add_done_callback(lambda _: self._release())
        return future


gate = Gate(1, 4)
block = threading.Event()
futures, refused = [], 0
for i in range(12):
    try:
        futures.append(gate.submit(lambda waited: (block.wait(10), waited)[1]))
    except Overloaded:
        refused += 1
check('gate: 12 simultaneous requests with 1 worker and 4 queue places give 5 accepted and 7 refused', len(futures) == 5 and refused == 7, (len(futures), refused))
block.set()
waits = [f.result(timeout=10) for f in futures]
check('gate: work is told how long it waited (non-negative numbers)', all(isinstance(x, float) and x >= 0 for x in waits), waits)
end = time.monotonic() + 5
while gate._held and time.monotonic() < end:
    time.sleep(0.01)
check('gate: slots are free again once the computation has finished', gate._held == 0, gate._held)
try:
    gate.submit(lambda w: 1).result(timeout=5)
    ok = True
except Overloaded:
    ok = False
check('gate: a new request is accepted after the slots are freed', ok)
gate._pool.shutdown(wait=True)

print('failed:', len(FAILS))
sys.exit(1 if FAILS else 0)
