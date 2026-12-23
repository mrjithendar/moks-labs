"""One JSON workload in Python, TypeScript and Go: the same answer first, then time, memory and start.

  python3 test.py run DIR         checks the answers, then every trial; writes the raw files and environment.txt to DIR
  python3 test.py show DIR FILE   prints one raw file
  python3 test.py recompute DIR   prints the report, from the files in DIR only
  python3 test.py selftest        a quick check of this program and of the three answers; prints no timing

The orders are made up from a fixed seed. Nothing but each language's standard library is used, and no network.
"""
import csv
import hashlib
import json
import os
import platform
import random
import statistics
import subprocess
import sys
import tempfile
import time
from pathlib import Path

HERE = Path(__file__).resolve().parent
RUNTIMES = ("python", "typescript", "go")
LOADS = (1_000, 10_000, 100_000)
WARMUPS, TIMED, BLOCKS, STARTS = 5, 10, 3, 10
FILES = {
    "runs.csv": ("block", "position", "lines", "runtime", "answer", "peak_kb", *(f"ms{n}" for n in range(1, TIMED + 1))),
    "starts.csv": ("trial", "position", "runtime", "ms"),
}
LIMIT = 19_000  # the lab desktop keeps the last 20,000 characters of each command


def orders(lines):
    """`lines` orders, always the same ones: about 2 in 100 are broken, and a customer has about 20."""
    r = random.Random(20261222)
    out = []
    for n in range(lines):
        o = {"id": n, "customer": f"customer-{r.randrange(max(lines // 20, 1)):05d}", "quantity": r.randint(1, 20), "cents": r.randint(50, 50_000), "note": "made up"}
        kind = r.random()
        if kind < 0.01:
            o["quantity"] = -1
        text = json.dumps(o, separators=(",", ":"))
        out.append(text[:-9] if 0.01 <= kind < 0.02 else text)
    return "\n".join(out) + "\n"


def build(folder):
    """Compiles the Go program with the installed Go and an empty cache; milliseconds and size."""
    env = {**os.environ, "GOCACHE": str(folder / "go-cache"), "GOPATH": str(folder / "go"), "GOTOOLCHAIN": "local", "GOFLAGS": "", "GOPROXY": "off", "CGO_ENABLED": "0"}
    start = time.monotonic()
    subprocess.run(["go", "build", "-o", str(folder / "work"), "work.go"], cwd=HERE, env=env, check=True, timeout=300)
    return round((time.monotonic() - start) * 1000), (folder / "work").stat().st_size


def commands(folder):
    return {"python": ["python3", str(HERE / "work.py")], "typescript": ["node", str(HERE / "work.ts")], "go": [str(folder / "work")]}


def call(command, path, warmups, runs):
    r = subprocess.run([*command, str(path), str(warmups), str(runs)], capture_output=True, text=True, timeout=600, env={**os.environ, "PYTHONDONTWRITEBYTECODE": "1"})
    if r.returncode:
        sys.exit(f"{command[0]} ended with {r.returncode}: {r.stderr.strip()[-500:]}")
    times, answer, peak = r.stdout.splitlines()
    return times.split(), answer, int(peak)


def same_answers(programs, paths):
    """The hand-written cases, then every load. Nothing is timed before all three agree."""
    expected = (HERE / "vectors.expected.json").read_text().strip()
    for name, command in programs.items():
        got = call(command, HERE / "vectors.jsonl", 0, 1)[1]
        if got != expected:
            sys.exit(f"{name} gives another answer for vectors.jsonl:\n  {got}\n  {expected}")
    for path in paths:
        answers = {name: call(command, path, 0, 1)[1] for name, command in programs.items()}
        if len(set(answers.values())) != 1:
            sys.exit(f"The answers for {path.name} differ: {answers}")


def quota():
    """The CPU limit of this container, if it has one."""
    try:
        most, period = Path("/sys/fs/cgroup/cpu.max").read_text().split()
        return "no limit" if most == "max" else f"limit {int(most) / int(period):g}"
    except (OSError, ValueError):
        return "limit unknown"


def environment(built):
    def first(*command):
        return subprocess.run(command, capture_output=True, text=True, check=True, env={**os.environ, "GOTOOLCHAIN": "local"}).stdout.split("\n")[0].strip()
    release = platform.freedesktop_os_release()
    return "\n".join([
        f"date: {time.strftime('%Y-%m-%d', time.gmtime())}",
        f"system: {release.get('PRETTY_NAME', 'Linux')}, {platform.machine()}, {os.cpu_count()} CPUs seen, {quota()}",
        f"load before the test: {os.getloadavg()[0]:.2f}",
        f"python: {first('python3', '--version')}", f"typescript: Node.js {first('node', '--version')}, types stripped by Node.js", f"go: {first('go', 'version')}",
        f"go build from an empty cache: {built[0]} ms, {built[1]} bytes",
    ]) + "\n"


def write(out, name, rows):
    with (out / name).open("w", newline="") as f:
        w = csv.writer(f, lineterminator="\n")
        w.writerow(FILES[name])
        w.writerows(rows)


def turns(trial):
    """Another runtime goes first each time."""
    k = trial % len(RUNTIMES)
    return enumerate(RUNTIMES[k:] + RUNTIMES[:k], 1)


def run(out, loads=LOADS, blocks=BLOCKS, starts=STARTS):
    out.mkdir(parents=True, exist_ok=True)
    with tempfile.TemporaryDirectory() as tmp:
        folder = Path(tmp)
        (out / "environment.txt").write_text(environment(build(folder)))
        programs = commands(folder)
        paths = {lines: folder / f"{lines}.jsonl" for lines in loads}
        for lines, path in paths.items():
            path.write_text(orders(lines))
        same_answers(programs, paths.values())
        print("The three programs give the same answers", flush=True)
        empty = folder / "empty.jsonl"
        empty.write_text("")
        rows = []
        for trial in range(1, starts + 1):
            for position, name in turns(trial):
                start = time.perf_counter_ns()
                call(programs[name], empty, 0, 1)
                rows.append((trial, position, name, f"{(time.perf_counter_ns() - start) / 1e6:.3f}"))
        write(out, "starts.csv", rows)
        rows = []
        for block in range(1, blocks + 1):
            for lines, path in paths.items():
                for position, name in turns(block):
                    times, answer, peak = call(programs[name], path, WARMUPS, TIMED)
                    rows.append((block, position, lines, name, hashlib.sha256(answer.encode()).hexdigest()[:12], peak, *times))
            print(f"block {block} of {blocks} done", flush=True)
        write(out, "runs.csv", rows)


def read(folder, name):
    with (folder / name).open(newline="") as f:
        return list(csv.DictReader(f))


def rank(values, share):
    """Nearest rank: a value that was measured, not one in between."""
    values = sorted(values)
    return values[max(-(-len(values) * share // 100), 1) - 1]


def report(folder):
    runs, starts = read(folder, "runs.csv"), read(folder, "starts.csv")
    out = [(folder / "environment.txt").read_text().strip(), "", "Read, parse, check, add up and sort, in milliseconds"]
    out.append(f"  {'lines':>7}  {'runtime':<10} {'runs':>4} {'p50':>9} {'p95':>9} {'fastest':>9} {'slowest':>9} {'lines/s':>10} {'peak MB':>8}")
    for lines in dict.fromkeys(r["lines"] for r in runs):
        mine = [r for r in runs if r["lines"] == lines]
        for name in RUNTIMES:
            these = [r for r in mine if r["runtime"] == name]
            ms = [float(r[f"ms{n}"]) for r in these for n in range(1, TIMED + 1)]
            if ms:
                p50 = rank(ms, 50)
                peak = statistics.median(int(r["peak_kb"]) for r in these) / 1000
                out.append(f"  {lines:>7}  {name:<10} {len(ms):>4} {p50:>9.2f} {rank(ms, 95):>9.2f} {min(ms):>9.2f} {max(ms):>9.2f} {int(lines) / p50 * 1000:>10.0f} {peak:>8.1f}")
        agree = len({r["answer"] for r in mine}) == 1
        out.append(f"  {'':>7}  {'the same answer in every process' if agree else 'THE ANSWERS DIFFER: the times cannot be compared'}")
    out += ["", "Start to end with an empty file, in milliseconds"]
    for name in RUNTIMES:
        ms = [float(r["ms"]) for r in starts if r["runtime"] == name]
        if ms:
            out.append(f"  {name:<10} {len(ms):>4} starts  p50 {rank(ms, 50):.1f}, fastest {min(ms):.1f}, slowest {max(ms):.1f}")
    out += ["", "Raw files (SHA-256)"]
    out += [f"  {name:<11} {hashlib.sha256((folder / name).read_bytes()).hexdigest()}" for name in FILES]
    out += ["", "One workload on one shared machine. It ranks these three programs, not the languages."]
    return "\n".join(out) + "\n"


def show(folder, name):
    text = (folder / name).read_text()
    if len(text) > LIMIT:
        sys.exit(f"{name} has {len(text)} characters; the lab desktop would cut it")
    print(text, end="")


def selftest():
    """The answers have to be equal, and the report has to notice when they aren't."""
    assert orders(1_000) == orders(1_000) and rank(range(1, 31), 95) == 29 and rank([3, 1, 2], 50) == 2
    with tempfile.TemporaryDirectory() as tmp:
        out = Path(tmp) / "out"
        run(out, loads=(200, 1_000), blocks=1, starts=1)
        rows = read(out, "runs.csv")
        assert len(rows) == 6 and "DIFFER" not in report(out), report(out)
        assert len((out / "runs.csv").read_text()) * len(LOADS) * BLOCKS / 2 < LIMIT
        rows[0]["answer"] = "0" * 12
        write(out, "runs.csv", [list(r.values()) for r in rows])
        assert "DIFFER" in report(out), "a planted difference was not reported"
    print("The program works and the three answers are the same. No timing was recorded.")


def main(args):
    match args:
        case ["run", out]:
            run(Path(out))
        case ["show", folder, name] if name in FILES:
            show(Path(folder), name)
        case ["recompute", folder]:
            print(report(Path(folder)), end="")
        case ["selftest"]:
            selftest()
        case _:
            sys.exit(__doc__)


if __name__ == "__main__":
    main(sys.argv[1:])
