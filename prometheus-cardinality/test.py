"""What do four relabeling rules save in Prometheus, and which questions can it no longer answer?

  python3 test.py run DIR         every trial; writes the raw files and environment.txt to DIR
  python3 test.py show DIR FILE   prints one raw file
  python3 test.py recompute DIR   prints the report, from the files in DIR only
  python3 test.py selftest        a quick check of this program; prints no result

A Prometheus of its own on 127.0.0.1 reads made-up metrics from exporter.py, with an empty database for each trial.
No other network. Standard library only.
"""
import csv
import hashlib
import json
import math
import os
import platform
import re
import socket
import statistics
import subprocess
import sys
import tempfile
import time
import urllib.parse
import urllib.request
from pathlib import Path

import exporter

HERE = Path(__file__).resolve().parent
RULES = {
    "none": "",
    "drop-internal": '- {source_labels: [__name__], regex: "proxy_internal_.*", action: drop}',
    "allowlist": '- {source_labels: [__name__], regex: "app_requests_total|app_request_duration_seconds_(sum|count)|app_cache_hits_total", action: keep}',
    "labeldrop": '- {regex: "session", action: labeldrop}',
}
QUESTIONS = {
    "requests": "sum(rate(app_requests_total[30s]))",
    "errors": 'sum(rate(app_requests_total{code="500"}[30s]))',
    "mean": "sum(rate(app_request_duration_seconds_sum[30s])) / sum(rate(app_request_duration_seconds_count[30s]))",
    "p95": "histogram_quantile(0.95, sum by (le) (rate(app_request_duration_seconds_bucket[30s])))",
    "cache_hits": "sum(app_cache_hits_total)",
}
PROXIES, TRIALS, SETTLE, WINDOW, INTERVAL = 40, 3, 12, 30, 2
COLUMNS = ("trial", "position", "rule", "offered", "scraped", "kept", "active", "rss_kb", "cpu_s", "window_s", *QUESTIONS, "cache_hits_true", "duplicates")
RAW = ("trials.csv",)
LIMIT = 19_000  # the lab desktop keeps the last 20,000 characters of each command


def free_port():
    with socket.socket() as s:
        s.bind(("127.0.0.1", 0))
        return s.getsockname()[1]


def get(url):
    with urllib.request.build_opener(urllib.request.ProxyHandler({})).open(url, timeout=10) as r:
        return r.read().decode()


def config(port, proxies, rule, interval):
    targets = "\n".join(f'      - {{targets: ["127.0.0.1:{port}"], labels: {{__metrics_path__: "/metrics/{n}", proxy: "p{n}"}}}}' for n in range(proxies))
    relabel = f"\n    metric_relabel_configs:\n      {RULES[rule]}" if RULES[rule] else ""
    return f"global: {{scrape_interval: {interval}s, scrape_timeout: {interval}s}}\nscrape_configs:\n  - job_name: made-up\n    static_configs:\n{targets}{relabel}\n"


def wait_for(url, process, what):
    end = time.monotonic() + 60
    while time.monotonic() < end:
        if process.poll() is not None:
            sys.exit(f"{what} ended with {process.returncode}")
        try:
            return get(url)
        except OSError:
            time.sleep(0.2)
    sys.exit(f"{what} did not answer within a minute")


def cpu_seconds(pid):
    fields = Path(f"/proc/{pid}/stat").read_text().rsplit(")", 1)[1].split()
    return (int(fields[11]) + int(fields[12])) / os.sysconf("SC_CLK_TCK")


def rss_kb(pid):
    return int(re.search(r"^VmRSS:\s+(\d+)", Path(f"/proc/{pid}/status").read_text(), re.M)[1])


def ask(base, query):
    """One number, or "" when Prometheus has nothing to answer with."""
    data = json.loads(get(f"{base}/api/v1/query?" + urllib.parse.urlencode({"query": query})))["data"]["result"]
    return "" if not data or math.isnan(float(data[0]["value"][1])) else f"{float(data[0]['value'][1]):.6g}"


def one(rule, trial, position, proxies, settle, window, interval):
    with tempfile.TemporaryDirectory() as tmp:
        metrics_port, port = free_port(), free_port()
        source = subprocess.Popen([sys.executable, "-B", str(HERE / "exporter.py"), str(metrics_port), str(proxies)], stderr=subprocess.DEVNULL)
        prometheus = None
        try:
            wait_for(f"http://127.0.0.1:{metrics_port}/metrics/0", source, "The exporter")
            Path(tmp, "prometheus.yml").write_text(config(metrics_port, proxies, rule, interval))
            with open(Path(tmp, "log"), "w") as log:
                prometheus = subprocess.Popen(["prometheus", f"--config.file={tmp}/prometheus.yml", f"--storage.tsdb.path={tmp}/data", f"--web.listen-address=127.0.0.1:{port}", "--log.level=error"],
                                              cwd=tmp, stdout=log, stderr=log)
            base = f"http://127.0.0.1:{port}"
            wait_for(f"{base}/-/ready", prometheus, "Prometheus")
            time.sleep(settle)
            before, start = cpu_seconds(prometheus.pid), time.monotonic()
            time.sleep(window)
            cpu, seconds = cpu_seconds(prometheus.pid) - before, time.monotonic() - start
            memory = rss_kb(prometheus.pid)
            up = ask(base, "sum(up)")
            if up != str(proxies):
                sys.exit(f"{rule}: Prometheus reads {up or 0} of {proxies} proxies")
            duplicates = re.search(r"^prometheus_target_scrapes_sample_duplicate_timestamp_total (\S+)", get(f"{base}/metrics"), re.M)
            row = {
                "trial": trial, "position": position, "rule": rule, "offered": exporter.PER_PROXY * proxies,
                "scraped": ask(base, "sum(scrape_samples_scraped)"), "kept": ask(base, "sum(scrape_samples_post_metric_relabeling)"),
                "active": ask(base, 'count({__name__=~"app_.+|proxy_internal_.+"})'), "rss_kb": memory, "cpu_s": f"{cpu:.2f}", "window_s": f"{seconds:.1f}",
                **{name: ask(base, query) for name, query in QUESTIONS.items()},
                "cache_hits_true": exporter.CACHE_HITS_PER_PROXY * proxies, "duplicates": int(float(duplicates[1])) if duplicates else "",
            }
            return [row[c] for c in COLUMNS]
        finally:
            for p in (prometheus, source):
                if p:
                    p.terminate()
                    p.wait(30)


def environment():
    r = subprocess.run(["prometheus", "--version"], capture_output=True, text=True, check=True)
    version = re.search(r"version (\S+)", r.stdout + r.stderr)[1]
    release = platform.freedesktop_os_release()
    return "\n".join([f"date: {time.strftime('%Y-%m-%d', time.gmtime())}", f"system: {release.get('PRETTY_NAME', 'Linux')}, {platform.machine()}, {os.cpu_count()} CPUs seen",
                      f"load before the test: {os.getloadavg()[0]:.2f}", f"prometheus: {version}", f"python: {platform.python_version()}",
                      f"fleet: {PROXIES} made-up proxies with {exporter.PER_PROXY} series each, read every {INTERVAL} s",
                      f"trials: {TRIALS} for each rule, {SETTLE} s to settle, then {WINDOW} s"]) + "\n"


def write(out, rows):
    with (out / "trials.csv").open("w", newline="") as f:
        w = csv.writer(f, lineterminator="\n")
        w.writerow(COLUMNS)
        w.writerows(rows)


def run(out, trials=TRIALS, proxies=PROXIES, settle=SETTLE, window=WINDOW, interval=INTERVAL):
    out.mkdir(parents=True, exist_ok=True)
    (out / "environment.txt").write_text(environment())
    rows, names = [], list(RULES)
    for trial in range(1, trials + 1):
        k = (trial - 1) % len(names)  # another rule goes first each time
        for position, rule in enumerate(names[k:] + names[:k], 1):
            rows.append(one(rule, trial, position, proxies, settle, window, interval))
        print(f"trial {trial} of {trials} done", flush=True)
    write(out, rows)


def read(folder):
    with (folder / "trials.csv").open(newline="") as f:
        return list(csv.DictReader(f))


def report(folder):
    rows = read(folder)
    out = [(folder / "environment.txt").read_text().strip(), "", "Series and cost, the median of the trials"]
    out.append(f"  {'rule':<14} {'trials':>6} {'scraped':>8} {'kept':>8} {'active':>8} {'fewer':>7} {'memory MB':>10} {'(range)':>13} {'CPU %':>6}")

    def middle(these, column):
        return statistics.median(float(r[column]) for r in these)

    per_rule = {rule: [r for r in rows if r["rule"] == rule] for rule in RULES}
    whole = middle(per_rule["none"], "active") if per_rule["none"] else None
    for rule, these in per_rule.items():
        if these:
            memory = sorted(int(r["rss_kb"]) / 1000 for r in these)
            fewer = f"{100 * (1 - middle(these, 'active') / whole):.1f}%" if whole else ""
            cpu = statistics.median(100 * float(r["cpu_s"]) / float(r["window_s"]) for r in these)
            out.append(f"  {rule:<14} {len(these):>6} {middle(these, 'scraped'):>8.0f} {middle(these, 'kept'):>8.0f} {middle(these, 'active'):>8.0f} {fewer:>7} "
                       f"{statistics.median(memory):>10.1f} {f'{memory[0]:.1f}-{memory[-1]:.1f}':>13} {cpu:>6.1f}")
    out += ["", "What the dashboards ask, answered in how many trials", "  " + f"{'rule':<14}" + "".join(f" {q:>10}" for q in QUESTIONS) + "   cache hits, against the true number"]
    for rule, these in per_rule.items():
        if these:
            cells = "".join(f" {f'{sum(r[q] != str() for r in these)}/{len(these)}':>10}" for q in QUESTIONS)
            right = sum(r["cache_hits"] != "" and float(r["cache_hits"]) == float(r["cache_hits_true"]) for r in these)
            out.append(f"  {rule:<14}{cells}   right in {right} of {len(these)}")
    out += ["", "Samples Prometheus refused as duplicates"]
    out += [f"  {rule:<14} {', '.join(r['duplicates'] or 'not reported' for r in these)}" for rule, these in per_rule.items() if these]
    out += ["", "Raw files (SHA-256)", *(f"  {name:<11} {hashlib.sha256((folder / name).read_bytes()).hexdigest()}" for name in RAW)]
    out += ["", "How many series a rule removes follows from the made-up fleet. It is not a figure for any real system."]
    return "\n".join(out) + "\n"


def show(folder, name):
    text = (folder / name).read_text()
    if len(text) > LIMIT:
        sys.exit(f"{name} has {len(text)} characters; the lab desktop would cut it")
    print(text, end="")


def selftest():
    """A tiny fleet for a few seconds: the rules have to do what they say. Memory, CPU and answers aren't said here."""
    page = [line for line in exporter.page().splitlines() if not line.startswith("#")]
    assert len(page) == len({line.rsplit(" ", 1)[0] for line in page}) == exporter.PER_PROXY, len(page)
    hits = sum(int(line.rsplit(" ", 1)[1]) for line in page if line.startswith("app_cache_hits_total"))
    assert hits == exporter.CACHE_HITS_PER_PROXY, hits
    with tempfile.TemporaryDirectory() as tmp:
        out = Path(tmp) / "out"
        run(out, trials=1, proxies=3, settle=4, window=4, interval=1)
        rows = {r["rule"]: r for r in read(out)}
        offered = 3 * exporter.PER_PROXY
        assert {name: int(r["scraped"]) for name, r in rows.items()} == dict.fromkeys(RULES, offered), rows
        assert {name: int(r["kept"]) for name, r in rows.items()} == {"none": offered, "drop-internal": offered - 3 * 400, "allowlist": 3 * (50 + 20 + 60), "labeldrop": offered}, rows
        assert int(rows["none"]["active"]) == offered and float(rows["none"]["cache_hits"]) == int(rows["none"]["cache_hits_true"]), rows["none"]
        assert all(rows["none"][q] for q in QUESTIONS), rows["none"]
        assert "right in 1 of 1" in report(out) and len((out / "trials.csv").read_text()) * TRIALS < LIMIT
    print("The program works. No result was recorded.")


def main(args):
    match args:
        case ["run", out]:
            run(Path(out))
        case ["show", folder, name] if name in RAW:
            show(Path(folder), name)
        case ["recompute", folder]:
            print(report(Path(folder)), end="")
        case ["selftest"]:
            selftest()
        case _:
            sys.exit(__doc__)


if __name__ == "__main__":
    main(sys.argv[1:])
