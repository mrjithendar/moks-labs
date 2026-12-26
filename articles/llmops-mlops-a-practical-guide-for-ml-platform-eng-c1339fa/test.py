import os, sys, json, subprocess, tempfile, importlib, textwrap

results = []


def check(ok, desc, detail=""):
    results.append(ok)
    line = ("ok     " if ok else "NOT OK ") + desc
    if not ok and detail:
        line += " -- saw: " + detail
    print(line)


def run(cmd, cwd=None, inp=None):
    try:
        p = subprocess.run(cmd, cwd=cwd, capture_output=True, text=True, timeout=60)
        return p.returncode, (p.stdout + p.stderr)
    except Exception as e:
        return 99, repr(e)


print("python", sys.version.split()[0])
print(run(["promtool", "--version"])[1].splitlines()[0])
print(run(["yq", "--version"])[1].strip())

root = tempfile.mkdtemp(dir=os.environ.get("TMPDIR", "/tmp"))

# ---------------- PromQL queries via promtool unit tests ----------------


def promql_case(name, desc, series, expr, eval_time, samples):
    # series: list of (selector, values); samples: list of (labels, value)
    lines = ["evaluation_interval: 1m", "tests:", "  - interval: 1m", "    input_series:"]
    for sel, vals in series:
        lines.append("      - series: '%s'" % sel)
        lines.append("        values: '%s'" % vals)
    lines.append("    promql_expr_test:")
    lines.append("      - expr: |")
    for l in expr.strip("\n").split("\n"):
        lines.append("          " + l)
    lines.append("        eval_time: %s" % eval_time)
    if samples:
        lines.append("        exp_samples:")
        for lab, val in samples:
            lines.append("          - labels: '%s'" % lab)
            lines.append("            value: %s" % val)
    else:
        lines.append("        exp_samples: []")
    path = os.path.join(root, name + ".yml")
    with open(path, "w") as f:
        f.write("\n".join(lines) + "\n")
    rc, out = run(["promtool", "test", "rules", path], cwd=root)
    check(rc == 0, desc, out.strip()[-400:])


# Article query, copied as it stands
FALLBACK = '''sum(rate(reports_total{path="rules"}[15m]))
  /
sum(rate(reports_total[15m]))'''
FAILURE = '''sum by (model) (rate(llm_requests_total{outcome!="ok"}[15m]))
  /
sum by (model) (rate(llm_requests_total[15m]))'''
AGE = 'time() - report_last_model_success_timestamp_seconds'
GUARDED = AGE + ' and report_last_model_success_timestamp_seconds > 0'

# 1 rules report per minute, 3 model reports per minute -> 1 of 4 fell back
promql_case("fallback", "fallback ratio query gives rules/(all) = 0.25 for 1 rules vs 3 model reports",
            [('reports_total{path="rules"}', '0+1x20'), ('reports_total{path="model"}', '0+3x20')],
            FALLBACK, "20m", [("{}", "0.25")])

# 8 ok, 1 error, 1 unusable per minute -> failure ratio 0.2
promql_case("failure", "model failure ratio query counts error+unusable over all calls per model = 0.2",
            [('llm_requests_total{provider="provider-a",model="model-a",outcome="ok"}', '0+8x20'),
             ('llm_requests_total{provider="provider-a",model="model-a",outcome="error"}', '0+1x20'),
             ('llm_requests_total{provider="provider-a",model="model-a",outcome="unusable"}', '0+1x20')],
            FAILURE, "20m", [('{model="model-a"}', "0.2")])

# gauge still 0 at eval time 10m = 600 s since start -> time() = 600
promql_case("age0", "age query with gauge 0 returns time() itself (600 at eval time 600 s)",
            [("report_last_model_success_timestamp_seconds", "0x20")], AGE, "10m", [("{}", "600")])

promql_case("age300", "age query with a real timestamp (300) returns the seconds since it (300 at 600 s)",
            [("report_last_model_success_timestamp_seconds", "300x20")], AGE, "10m", [("{}", "300")])

promql_case("guard0", "guarded age query returns nothing while the gauge is still 0",
            [("report_last_model_success_timestamp_seconds", "0x20")], GUARDED, "10m", [])

promql_case("guard300", "guarded age query still returns the age once the gauge is above 0",
            [("report_last_model_success_timestamp_seconds", "300x20")], GUARDED, "10m", [("{}", "300")])

# ---------------- scrape job and Service ----------------
# Article text, copied as it stands
JOB = '''# Add to the Prometheus scrape_configs in the tools repository (observability/prometheus),
# next to the jithendar-com job. The headless Service moks-metrics resolves to every MOKS pod.
- job_name: moks
  metrics_path: /metrics
  dns_sd_configs:
    - names: [moks-metrics.moks.svc.cluster.local]
      type: A
      port: 9464
  relabel_configs:
    - {target_label: service, replacement: moks}
'''
SERVICE = '''apiVersion: v1
kind: Service
metadata:
  name: moks-metrics
spec:
  clusterIP: None
  selector: {app: moks}
  ports:
    - {name: metrics, port: 9464, targetPort: 9464}
'''
# The fragment is a list item, so it goes under a scrape_configs key (wrapper added by the test)
prom = os.path.join(root, "prometheus.yml")
with open(prom, "w") as f:
    f.write("scrape_configs:\n" + JOB)
svc = os.path.join(root, "service.yml")
with open(svc, "w") as f:
    f.write(SERVICE)

rc, out = run(["promtool", "check", "config", prom], cwd=root)
check(rc == 0, "scrape job from the article is a valid Prometheus scrape config", out.strip()[-400:])


def to_json(path):
    for cmd in (["yq", "-o=json", ".", path], ["yq", ".", path]):
        rc, out = run(cmd)
        if rc == 0:
            try:
                return json.loads(out)
            except Exception:
                pass
    return None


j = to_json(prom)
s = to_json(svc)
try:
    dns = j["scrape_configs"][0]["dns_sd_configs"][0]
    spec = s["spec"]
    name = s["metadata"]["name"]
    port_ok = dns["port"] == spec["ports"][0]["port"] == 9464
    name_ok = dns["names"][0].startswith(name + ".") and dns["type"] == "A"
    headless = spec["clusterIP"] == "None"
    check(port_ok and name_ok and headless,
          "headless Service (clusterIP None) name and port 9464 match the DNS A-record scrape job",
          json.dumps([dns, spec, name]))
except Exception as e:
    check(False, "headless Service and scrape job agree", repr(e))

# ---------------- the instrumented service logic ----------------
# prometheus_client is not installed here and cannot be downloaded, so a tiny stand-in
# module (written below) provides Counter, Gauge and start_http_server. This tests the
# article's own logic (labels created up front, counting), not the real client library.
STUB = '''import time


class _Child:
    def __init__(self):
        self.v = 0.0

    def inc(self, n=1):
        self.v += n


class Counter:
    def __init__(self, name, doc, labelnames=()):
        self.name = name
        self.labelnames = list(labelnames)
        self.children = {}

    def labels(self, *a, **k):
        key = tuple(k[l] for l in self.labelnames) if k else tuple(a)
        return self.children.setdefault(key, _Child())


class Gauge:
    def __init__(self, name, doc):
        self.v = 0.0

    def set_to_current_time(self):
        self.v = time.time()


def start_http_server(port):
    raise RuntimeError("no network in this test")
'''

# Article code, copied as it stands
SERVICE_PY = r'''import random
import time

from prometheus_client import Counter, Gauge, start_http_server

# Models come from configuration, never from request data, so the label stays bounded.
CONFIGURED_MODELS = [("provider-a", "model-a")]
OUTCOMES = ["ok", "error", "unusable"]
PATHS = ["model", "rules"]

LLM_REQUESTS = Counter(
    "llm_requests_total",
    "Model calls by provider, model and outcome.",
    ["provider", "model", "outcome"],
)
REPORTS = Counter(
    "reports_total",
    "Reports produced, by the path that built them.",
    ["path"],
)
LAST_MODEL_SUCCESS = Gauge(
    "report_last_model_success_timestamp_seconds",
    "Unix time of the last report built from a usable model answer.",
)

# Labelled series do not exist until first used, so export them at 0 up front.
for provider, model in CONFIGURED_MODELS:
    for outcome in OUTCOMES:
        LLM_REQUESTS.labels(provider=provider, model=model, outcome=outcome)
for path in PATHS:
    REPORTS.labels(path=path)


def call_model(provider: str, model: str) -> str | None:
    """Stand-in for a real provider call. Returns None when the answer is unusable."""
    roll = random.random()
    if roll < 0.1:
        raise RuntimeError("provider error")
    if roll < 0.3:
        return None
    return "a structured report"


def build_report() -> str:
    provider, model = CONFIGURED_MODELS[0]
    try:
        answer = call_model(provider, model)
    except RuntimeError:
        LLM_REQUESTS.labels(provider=provider, model=model, outcome="error").inc()
        answer = None
    else:
        outcome = "ok" if answer is not None else "unusable"
        LLM_REQUESTS.labels(provider=provider, model=model, outcome=outcome).inc()

    if answer is None:
        REPORTS.labels(path="rules").inc()
        return "a report built from rules"

    REPORTS.labels(path="model").inc()
    LAST_MODEL_SUCCESS.set_to_current_time()
    return answer


if __name__ == "__main__":
    start_http_server(8000)
    while True:
        build_report()
        time.sleep(1)
'''

sd = os.path.join(root, "svc")
os.makedirs(sd)
with open(os.path.join(sd, "prometheus_client.py"), "w") as f:
    f.write(STUB)
with open(os.path.join(sd, "report_service.py"), "w") as f:
    f.write(SERVICE_PY)
sys.path.insert(0, sd)

try:
    rs = importlib.import_module("report_service")
    imported = True
except TypeError as e:
    imported = False
    err = repr(e)
if sys.version_info < (3, 10):
    check(not imported, "on Python < 3.10 the script fails with TypeError at 'str | None'", "imported fine" if imported else "")
else:
    check(imported, "on Python >= 3.10 the script's functions are defined without error", "" if imported else err)

if imported:
    def vals(counter):
        return {k: c.v for k, c in counter.children.items()}

    lr = vals(rs.LLM_REQUESTS)
    rp = vals(rs.REPORTS)
    check(lr == {("provider-a", "model-a", o): 0.0 for o in ("ok", "error", "unusable")}
          and rp == {("model",): 0.0, ("rules",): 0.0} and rs.LAST_MODEL_SUCCESS.v == 0.0,
          "all labelled series (ok/error/unusable, model/rules) exist at 0 before any call, gauge is 0",
          json.dumps([list(map(str, lr.items())), list(map(str, rp.items())), rs.LAST_MODEL_SUCCESS.v]))

    def key(o):
        return ("provider-a", "model-a", o)

    # forced error
    def boom(p, m):
        raise RuntimeError("provider error")
    rs.call_model = boom
    r = rs.build_report()
    check(vals(rs.LLM_REQUESTS)[key("error")] == 1 and vals(rs.REPORTS)[("rules",)] == 1
          and rs.LAST_MODEL_SUCCESS.v == 0.0 and r == "a report built from rules",
          "a provider error counts as outcome=error, builds a rules report and does not set the gauge")

    # forced unusable
    rs.call_model = lambda p, m: None
    r = rs.build_report()
    check(vals(rs.LLM_REQUESTS)[key("unusable")] == 1 and vals(rs.REPORTS)[("rules",)] == 2
          and vals(rs.LLM_REQUESTS)[key("ok")] == 0 and rs.LAST_MODEL_SUCCESS.v == 0.0,
          "an unusable answer counts as outcome=unusable (not ok), falls back to rules, gauge stays 0")

    # forced ok
    rs.call_model = lambda p, m: "a structured report"
    r = rs.build_report()
    check(vals(rs.LLM_REQUESTS)[key("ok")] == 1 and vals(rs.REPORTS)[("model",)] == 1
          and rs.LAST_MODEL_SUCCESS.v > 0 and r == "a structured report",
          "a usable answer counts as ok, builds a model report and sets the last-success gauge")

    # random run: every call counted exactly once, every report once
    import random
    random.seed(7)
    n = 300
    import report_service as m2
    # restore the article's own call_model by re-executing the file in a fresh namespace
    ns = {"__name__": "fresh"}
    exec(compile(SERVICE_PY, "report_service.py", "exec"), ns)
    for _ in range(n):
        ns["build_report"]()
    lr = {k[2]: c.v for k, c in ns["LLM_REQUESTS"].children.items()}
    rp = {k[0]: c.v for k, c in ns["REPORTS"].children.items()}
    check(sum(lr.values()) == n and sum(rp.values()) == n,
          "over 300 random calls: model-call outcomes add up to 300 and reports add up to 300",
          json.dumps([lr, rp]))
    check(rp["model"] == lr["ok"] and rp["rules"] == lr["error"] + lr["unusable"],
          "reports from the model equal ok calls; rules reports equal error + unusable calls",
          json.dumps([lr, rp]))

print()
bad = results.count(False)
print("%d checks, %d NOT OK" % (len(results), bad))
sys.exit(1 if bad else 0)
