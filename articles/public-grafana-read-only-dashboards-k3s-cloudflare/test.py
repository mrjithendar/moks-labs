import json, os, subprocess, sys, tempfile

work = tempfile.mkdtemp(prefix="promql_", dir=os.environ.get("TMPDIR", "/tmp"))
print(subprocess.run(["promtool", "--version"], capture_output=True, text=True).stdout.splitlines()[0])

# An empty-ish rule file, only so that promtool's unit test format is complete.
with open(os.path.join(work, "rules.yml"), "w") as f:
    json.dump({"groups": [{"name": "g", "rules": [{"record": "dummy", "expr": "vector(1)"}]}]}, f)

failed = 0
counter = [0]


def check(say, series, expr, expected):
    """expected: None for an empty result, or a list of (labels, value)."""
    global failed
    counter[0] += 1
    name = "t%d.yml" % counter[0]
    case = {
        "interval": "1m",
        "input_series": [{"series": s, "values": v} for s, v in series],
        "promql_expr_test": [{"expr": expr, "eval_time": "10m"}],
    }
    if expected:
        case["promql_expr_test"][0]["exp_samples"] = [{"labels": l, "value": v} for l, v in expected]
    doc = {"rule_files": ["rules.yml"], "evaluation_interval": "1m", "tests": [case]}
    with open(os.path.join(work, name), "w") as f:
        json.dump(doc, f)
    r = subprocess.run(["promtool", "test", "rules", name], cwd=work, capture_output=True, text=True, timeout=60)
    if r.returncode == 0:
        print("ok - " + say)
    else:
        failed += 1
        print("NOT OK - " + say)
        print((r.stdout + r.stderr)[-700:])


# 1. CPU used (Grafana variables do not appear in this query; query copied as is)
cpu_series = [
    ('container_cpu_usage_seconds_total{job="kubernetes-cadvisor",container="app",pod="p"}', "0+60x10"),
    ('container_cpu_usage_seconds_total{job="kubernetes-cadvisor",pod="p"}', "0+60x10"),
    ('container_cpu_usage_seconds_total{job="kubernetes-cadvisor",container="POD",pod="p"}', "0+60x10"),
    ('machine_cpu_cores{job="kubernetes-cadvisor"}', "4+0x10"),
]
cpu_q = ('sum(rate(container_cpu_usage_seconds_total{job="kubernetes-cadvisor", container!="",container!="POD"}[5m]))\n'
         '  / sum(machine_cpu_cores{job="kubernetes-cadvisor"})')
check("CPU used: container!=\"\" and container!=\"POD\" count the 1 busy core once (1 of 4 cores = 0.25)",
      cpu_series, cpu_q, [("{}", 0.25)])
cpu_q_unfiltered = ('sum(rate(container_cpu_usage_seconds_total{job="kubernetes-cadvisor"}[5m]))\n'
                    '  / sum(machine_cpu_cores{job="kubernetes-cadvisor"})')
check("CPU used without the container filters counts the same CPU more than once (0.75 here, not 0.25)",
      cpu_series, cpu_q_unfiltered, [("{}", 0.75)])

# 2. p95 from a histogram. $namespace and $workload set to All, which Grafana turns into .*
buckets = []
for w in ("w1", "w2"):
    for le, inc in (("100", 300), ("500", 600), ("+Inf", 600)):
        buckets.append(('istio_request_duration_milliseconds_bucket{job="envoy-stats",reporter="destination",'
                        'destination_workload_namespace="shop",destination_workload="%s",le="%s"}' % (w, le),
                        "0+%dx10" % inc))
sel = ('istio_request_duration_milliseconds_bucket{job="envoy-stats", reporter="destination", '
       'destination_workload_namespace=~".*", destination_workload=~".*"}')
q_le = 'histogram_quantile(0.95, sum by (le) (rate(%s[5m])))' % sel
check("p95: sum by (le) keeps the bucket boundaries and gives a percentile (460 ms for these buckets)",
      buckets, q_le, [("{}", 460)])
q_nole = 'histogram_quantile(0.95, sum(rate(%s[5m])))' % sel
check("p95: dropping le from the sum leaves histogram_quantile with nothing (empty result)",
      buckets, q_nole, None)

# 3. or vector(0). $__range set to 10m and $repository to .* (no gha series exists)
dummy = [('other_metric{job="x"}', "1+0x10")]
q_or = 'round(sum(increase(gha_completed_jobs_total{job="arc", repository=~".*"}[10m]))) or vector(0)'
check("Jobs finished: with or vector(0) and no data the panel shows 0", dummy, q_or, [("{}", 0)])
q_plain = 'round(sum(increase(gha_completed_jobs_total{job="arc", repository=~".*"}[10m])))'
check("Jobs finished: without or vector(0) and no data the result is empty (No data)", dummy, q_plain, None)

# 4. First-sample problem. $__range set to 10m; a counter that first appears at minute 5 with value 5
new = [('x{k="new"}', "_ _ _ _ _ 5 5 5 5 5 5")]
check("increase() alone loses the first value of a series that appears inside the window (0)",
      new, "increase(x[10m])", [('{k="new"}', 0)])
q_fix = "increase(x[10m])\n  + (min_over_time(x[10m]) unless x offset 10m)"
check("increase() plus min_over_time(...) unless x offset recovers the first value (5)",
      new, q_fix, [('{k="new"}', 5)])

print("%d check(s) failed" % failed)
sys.exit(1 if failed else 0)
