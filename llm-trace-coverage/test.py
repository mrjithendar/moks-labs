"""Does every model call of an agent leave a trace? Counted against the pretend model's own list of calls.

  python3 test.py run DIR         every trial; writes the raw files and environment.txt to DIR
  python3 test.py show DIR FILE   prints one raw file
  python3 test.py recompute DIR   prints the report, from the files in DIR only
  python3 test.py selftest        a quick check of this program; prints no result

No model, account, key or network is used, so it costs nothing. Python's standard library and the OpenTelemetry SDK.
"""
import csv
import hashlib
import json
import os
import platform
import subprocess
import sys
import tempfile
import time
from pathlib import Path

HERE = Path(__file__).resolve().parent
LIBRARY = os.environ.get("MOKS_LAB_OTEL", "/opt/moks-lab/opentelemetry-sdk-1.45.2")  # agent.py has the same line
RECORDINGS = ("after-parsing", "around-call", "threads", "threads-context")
PROCESSORS = ("batch", "simple")
FAILURES = ("none", "tool-error", "timeout", "malformed", "killed")
TRIALS = 3
COLUMNS = ("trial", "recording", "processor", "failure", "exit", "steps_done", "calls", "traced", "elsewhere", "failed_calls", "failed_spans", "tokens", "tokens_traced")
RAW = ("coverage.csv", "sample.jsonl")
LIMIT = 19_000  # the lab desktop keeps the last 20,000 characters of each command


def lines(path):
    return [json.loads(line) for line in path.read_text().splitlines()] if path.exists() else []


def count(calls, spans, root):
    """How many calls have a span in the run's own trace, how many have one elsewhere, and what the spans say."""
    mine = {s["attributes"]["lab.call_id"]: s for s in spans if "lab.call_id" in s["attributes"] and s["trace"] == root}
    others = {s["attributes"]["lab.call_id"] for s in spans if "lab.call_id" in s["attributes"] and s["trace"] != root}
    ids = {c["id"] for c in calls}
    return {
        "calls": len(calls), "traced": len(ids & set(mine)), "elsewhere": len(ids & (others - set(mine))),
        "failed_calls": sum(c["failed"] for c in calls), "failed_spans": sum(s["status"] == "ERROR" for s in mine.values()),
        "tokens": sum(c["input"] + c["output"] for c in calls),
        "tokens_traced": sum(s["attributes"].get("gen_ai.usage.input_tokens", 0) + s["attributes"].get("gen_ai.usage.output_tokens", 0) for s in mine.values()),
    }


def one(recording, processor, failure, trial):
    with tempfile.TemporaryDirectory() as tmp:
        folder = Path(tmp)
        r = subprocess.run([sys.executable, str(HERE / "agent.py"), recording, processor, failure, tmp], capture_output=True, text=True, timeout=60)
        if r.returncode != (-9 if failure == "killed" else 0):
            sys.exit(f"{recording}, {processor}, {failure} ended with {r.returncode}: {r.stderr.strip()[-500:]}")
        spans = lines(folder / "spans.jsonl")
        done = lines(folder / "done.json")
        got = count(lines(folder / "calls.jsonl"), spans, lines(folder / "run.json")[0]["trace"])
        row = {"trial": trial, "recording": recording, "processor": processor, "failure": failure, "exit": r.returncode, "steps_done": done[0]["steps"] if done else "", **got}
        return [row[c] for c in COLUMNS], spans


def environment():
    found = sorted(p.name for p in Path(LIBRARY).glob("opentelemetry_sdk-*.dist-info"))
    if len(found) != 1:
        sys.exit(f"The OpenTelemetry SDK is not in {LIBRARY}")
    release = platform.freedesktop_os_release()
    return "\n".join([f"date: {time.strftime('%Y-%m-%d', time.gmtime())}", f"system: {release.get('PRETTY_NAME', 'Linux')}, {platform.machine()}",
                      f"python: {platform.python_version()}", f"opentelemetry-sdk: {found[0].split("-")[1].removesuffix(".dist")}, default settings of both span processors", f"trials: {TRIALS}"]) + "\n"


def write(out, rows):
    with (out / "coverage.csv").open("w", newline="") as f:
        w = csv.writer(f, lineterminator="\n")
        w.writerow(COLUMNS)
        w.writerows(rows)


def run(out, trials=TRIALS):
    out.mkdir(parents=True, exist_ok=True)
    (out / "environment.txt").write_text(environment())
    rows = []
    for trial in range(1, trials + 1):
        for recording in RECORDINGS:
            for processor in PROCESSORS:
                for failure in FAILURES:
                    row, spans = one(recording, processor, failure, trial)
                    rows.append(row)
                    if (trial, recording, processor, failure) == (1, "around-call", "batch", "timeout"):
                        (out / "sample.jsonl").write_text("".join(json.dumps(s, separators=(",", ":")) + "\n" for s in spans))
        print(f"trial {trial} of {trials} done", flush=True)
    write(out, rows)


def read(folder):
    with (folder / "coverage.csv").open(newline="") as f:
        return list(csv.DictReader(f))


def report(folder):
    rows = read(folder)
    out = [(folder / "environment.txt").read_text().strip()]

    def table(title, cell):
        out.extend(["", title, "  " + f"{'recorded':<16} {'processor':<9}" + "".join(f" {f:>13}" for f in FAILURES)])
        for recording in RECORDINGS:
            for processor in PROCESSORS:
                cells = []
                for failure in FAILURES:
                    these = [r for r in rows if (r["recording"], r["processor"], r["failure"]) == (recording, processor, failure)]
                    cells.append(cell(these) if these else "no data")
                if any(c != "no data" for c in cells):
                    out.append("  " + f"{recording:<16} {processor:<9}" + "".join(f" {c:>13}" for c in cells))

    def total(these, column):
        return sum(int(r[column]) for r in these)

    table("Model calls found in the run's own trace / calls the model counted", lambda t: f"{total(t, 'traced')}/{total(t, 'calls')}")
    table("Calls whose span is in another trace", lambda t: str(total(t, "elsewhere")))
    table("Tokens in the trace, share of the tokens used", lambda t: f"{100 * total(t, 'tokens_traced') / total(t, 'tokens'):.1f}%")
    table("Failed calls marked as failed / failed calls", lambda t: f"{total(t, 'failed_spans')}/{total(t, 'failed_calls')}")
    table("Steps the agent finished / steps (10 a run)", lambda t: f"{sum(int(r['steps_done'] or 0) for r in t)}/{10 * len(t)}")
    out += ["", "Raw files (SHA-256)"]
    out += [f"  {name:<13} {hashlib.sha256((folder / name).read_bytes()).hexdigest()}" for name in RAW]
    out += ["", "A small made-up agent, not MOKS itself. Not tested: a collector, sampling, streaming answers, async code."]
    return "\n".join(out) + "\n"


def show(folder, name):
    text = (folder / name).read_text()
    if len(text) > LIMIT:
        sys.exit(f"{name} has {len(text)} characters; the lab desktop would cut it")
    print(text, end="")


def selftest():
    """The counting on hand-written spans, then one trial to see that every run ends the way it should."""
    calls = [{"id": "a", "failed": False, "input": 1, "output": 2}, {"id": "b", "failed": True, "input": 3, "output": 0}, {"id": "c", "failed": False, "input": 5, "output": 5}]
    spans = [{"trace": "1", "status": "UNSET", "attributes": {"lab.call_id": "a", "gen_ai.usage.input_tokens": 1, "gen_ai.usage.output_tokens": 2}},
             {"trace": "1", "status": "UNSET", "attributes": {"lab.call_id": "a"}}, {"trace": "2", "status": "ERROR", "attributes": {"lab.call_id": "b"}}, {"trace": "1", "status": "UNSET", "attributes": {}}]
    got = count(calls, spans[:1] + spans[2:], "1")
    assert got == {"calls": 3, "traced": 1, "elsewhere": 1, "failed_calls": 1, "failed_spans": 0, "tokens": 16, "tokens_traced": 3}, got
    assert count(calls, spans[:2], "1")["traced"] == 1, "a call with two spans was counted twice"
    with tempfile.TemporaryDirectory() as tmp:
        out = Path(tmp) / "out"
        run(out, trials=1)
        rows = read(out)
        assert len(rows) == len(RECORDINGS) * len(PROCESSORS) * len(FAILURES), len(rows)
        for r in rows:
            expected = {"none": 10, "killed": None}.get(r["failure"], 12)
            assert expected is None and int(r["calls"]) >= 1 or int(r["calls"]) == expected, r
            assert int(r["failed_calls"]) == (2 if r["failure"] == "timeout" else 0), r
        assert (out / "sample.jsonl").exists() and report(out)
        assert len((out / "coverage.csv").read_text()) * TRIALS < LIMIT and len((out / "sample.jsonl").read_text()) < LIMIT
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
