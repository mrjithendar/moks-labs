import re
import sys
from dataclasses import dataclass
from fnmatch import fnmatchcase
from types import SimpleNamespace

print("python", sys.version.split()[0])
fails = 0


def check(ok, text, seen=""):
    global fails
    if ok:
        print("ok", text)
    else:
        fails += 1
        print("NOT OK", text, "| seen:", seen)


# ---- RRF, copied from the article (RRF_K defined as the article states) ----
RRF_K = 60


def rrf(*rankings: list[str]) -> list[tuple[str, float]]:
    scores: dict[str, float] = {}
    for ranking in rankings:
        for rank, cid in enumerate(ranking):
            scores[cid] = scores.get(cid, 0.0) + 1.0 / (RRF_K + rank + 1)
    return sorted(scores.items(), key=lambda kv: kv[1], reverse=True)


kw = ["A", "K2", "K3"]
vec = ["V1", "V2", "A"]
res = dict(rrf(kw, vec))
check(round(res["A"], 4) == 0.0323, "first by keyword and third by vector scores 0.0323", res["A"])
check(round(res["V1"], 4) == 0.0164, "first in only one list scores 0.0164", res["V1"])
check(res["A"] > res["V1"], "agreement between rankers beats a single first place")

ident = ["B"]
doubled = rrf(kw, vec, ident, ident)
d = dict(doubled)
check(round(d["B"], 4) == 0.0328, "identifier ranking passed twice gives top chunk 2/61 = 0.0328", d["B"])
check(doubled[0][0] == "B" and d["B"] > d["A"], "doubled identifier top chunk beats the agreement chunk", doubled[:2])
single = dict(rrf(kw, vec, ident))
check(single["B"] < single["A"], "without doubling, the identifier chunk would lose to agreement", single)


# ---- access, can_read/_covers copied; Principal/Grant/grants are made-up stand-ins ----
@dataclass
class Grant:
    environment: str
    namespace: str


@dataclass
class Principal:
    bindings: list


def grants(principal):
    return principal.bindings


def can_read(principal: Principal, environment: str, namespace: str) -> bool:
    return any(_covers(g, environment, namespace) for g in grants(principal))


def _covers(g: Grant, environment: str, namespace: str) -> bool:
    return (environment == "*" or fnmatchcase(environment, g.environment)) and (namespace == "*" or fnmatchcase(namespace, g.namespace))


p = Principal([Grant("prod", "team-a"), Grant("dev", "team-b")])
check(not can_read(p, "prod", "team-b"), "prod/team-a + dev/team-b may not read prod/team-b")
check(can_read(p, "prod", "team-a"), "may read prod/team-a")
check(can_read(p, "dev", "team-b"), "may read dev/team-b")
check(not can_read(p, "dev", "team-a"), "may not read dev/team-a")
check(can_read(p, "*", "team-a"), "document with wildcard environment is readable by a matching namespace grant")
check(can_read(Principal([Grant("pr*", "team-*")]), "prod", "team-z"), "fnmatch pattern grants cover matching values")

# ---- skill scoring, lines copied inside a wrapper with stub skill objects ----


def score_skill(sk, requested, finding_kinds, question):
    score = 0
    if sk.name == requested:
        score += 100
    hit_kinds = sorted(finding_kinds & set(sk.meta.triggers.findings))
    if hit_kinds:
        score += 3 * len(hit_kinds)
    words = sorted({m.group(0).lower() for r in sk.keyword_res for m in [r.search(question)] if m})
    if words:
        score += len(words)
    return score


def mk(name, findings, kws):
    return SimpleNamespace(name=name, meta=SimpleNamespace(triggers=SimpleNamespace(findings=findings)),
                           keyword_res=[re.compile(re.escape(k), re.I) for k in kws])


s_find = mk("crashloop-triage", ["crashloop"], [])
s_word = mk("other", [], ["crash"])
q = "why does it crash"
check(score_skill(s_find, None, {"crashloop"}, q) == 3, "one finding match scores 3")
check(score_skill(s_word, None, set(), q) == 1, "one keyword match scores 1")
check(score_skill(s_find, None, {"crashloop"}, q) > score_skill(s_word, None, set(), q), "evidence outranks wording")
check(score_skill(s_word, "other", set(), q) == 101, "a requested skill gets +100")


# ---- gate helper, copied ----
def _gate(name: str, failures: list[str], total: int) -> dict:
    return {"name": name, "passed": not failures, "checked": total, "failures": failures[:20]}


g1 = _gate("x", [], 4)
check(g1["passed"] is True and g1["checked"] == 4 and g1["failures"] == [], "gate with no failures passes", g1)
g2 = _gate("x", [f"f{i}" for i in range(25)], 30)
check(g2["passed"] is False and len(g2["failures"]) == 20 and g2["checked"] == 30, "gate with failures fails and lists at most 20", g2["passed"])

# ---- exclusion_reason, copied; regexes are made-up assumptions (article omits them) ----
SECRET_PATHS = re.compile(r"(^|/)(\.env|id_rsa|secrets?\.ya?ml)$")
BINARY = re.compile(r"\x00")
PRIVATE_KEY = re.compile(r"-----BEGIN [A-Z ]*PRIVATE KEY-----")
K8S_SECRET = re.compile(r"(?m)^kind:\s*Secret\s*$")


def exclusion_reason(path: str, text: str) -> str | None:
    if SECRET_PATHS.search(path):
        return "path matches secret-file patterns"
    if BINARY.search(text[:4000]):
        return "binary content"
    if PRIVATE_KEY.search(text):
        return "contains a private key"
    if K8S_SECRET.search(text) and re.search(r"(?m)^(data|stringData):", text):
        return "Kubernetes Secret manifest with data"


with_data = "apiVersion: v1\nkind: Secret\nmetadata:\n  name: x\ndata:\n  k: dg==\n"
no_data = "apiVersion: v1\nkind: Secret\nmetadata:\n  name: x\n"
check(exclusion_reason("deploy/s.yaml", with_data) == "Kubernetes Secret manifest with data", "Secret manifest with data is excluded with its reason")
check(exclusion_reason("deploy/s.yaml", no_data) is None, "Secret manifest without data returns nothing")
check(exclusion_reason("docs/runbook.md", "# hello") is None, "ordinary file returns nothing")
check(exclusion_reason("a/.env", "x") == "path matches secret-file patterns", "secret path returns its reason")

print("failures:", fails)
sys.exit(1 if fails else 0)
