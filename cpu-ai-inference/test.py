"""How fast are bge-m3 and small language models on a CPU limit of two shared vCPUs? Measured through Ollama's API.

  python3 test.py run DIR         every trial; writes the raw file and environment.txt to DIR
  python3 test.py show DIR FILE   prints one raw file
  python3 test.py recompute DIR   prints the report, from the files in DIR only
  python3 test.py selftest        a quick check of this program with a pretend Ollama; prints no result
  python3 test.py try             one short round with the real Ollama; prints no result

It starts an Ollama of its own on this machine only, with models that are already on the disk. No account, key or
download. Python's standard library.
"""
import csv
import hashlib
import http.client
import json
import os
import platform
import random
import shutil
import signal
import socket
import statistics
import subprocess
import sys
import tempfile
import time
from pathlib import Path

HERE = Path(__file__).resolve().parent
STORE = Path(os.environ.get("MOKS_LAB_MODELS", "/var/lib/desktop/lab-models"))
OLLAMA = os.environ.get("MOKS_LAB_OLLAMA", str(STORE / "ollama-0.40.16/bin/ollama"))
EMBEDDER = "bge-m3:567m"
WRITERS = ("qwen2.5:0.5b", "qwen3:0.6b", "llama3.2:1b", "qwen3:1.7b")
# The SHA-256 of each manifest, whose start Ollama's library shows as the model's id: other weights are another test.
WEIGHTS = {
    "bge-m3:567m": "7907646426070047a77226ac3e684fbbe8410524f7b4a74d02837e43f2146bab",
    "qwen2.5:0.5b": "a8b0c51577010a279d933d14c2a8ab4b268079d44c5c8830c0a93900f1827c67",
    "qwen3:0.6b": "7df6b6e09427a769808717c0a93cadc4ae99ed4eb8bf5ca557c90846becea435",
    "llama3.2:1b": "baf6a787fdffd633537aa2eb51cfd54cb93ff08e28040095462bb63daf552878",
    "qwen3:1.7b": "8f68893c685c3ddff2aa3fffce2aa60a30bb2da65ca488b61fff134a4d1730e7",
}
ROUNDS, QUERIES, CHUNKS, ANSWERS, TOKENS, CONTEXT = 3, 7, 32, 2, 128, 2048
COLUMNS = ("round", "model", "what", "trial", "seconds", "tokens_in", "tokens_out", "first_token_s", "tokens_per_s",
           "own_cpu_s", "other_cpu_s", "steal_s", "throttled_s", "memory_mib", "disk_mib")
RAW = ("trials.csv",)
LIMIT = 19_000  # the lab desktop keeps the last 20,000 characters of each command
TICK = os.sysconf("SC_CLK_TCK")
MIB = 1024 * 1024

QUESTIONS = (
    "How do I renew a certificate on k3s before it expires?", "Why does my pod restart every five minutes?",
    "Which node ran out of memory last night?", "How can I restore one table from a PostgreSQL backup?",
    "What does the exit code 137 of a container mean?", "How do I move an Ingress to the Gateway API?",
    "Why is the disk of a worker full although the logs are small?",
)
NOTE = ("The api deployment runs three replicas on two nodes. At 09:14 one node reported memory pressure and two pods were "
        "evicted. The third took all requests, its latency rose to four seconds and the readiness probe began to fail. "
        "The on-call engineer drained the node, and the pods came back on another one eleven minutes later.")


def chunks(number, seed=7):
    """Made-up runbook text in pieces of 1,300 characters, the length of an article's chunk. The same on every run."""
    pick = random.Random(seed)
    things = ("the ingress gateway", "the database pod", "a worker node", "the backup job", "the message queue", "the metrics server", "the certificate", "the storage volume")
    states = ("stops answering", "is replaced", "runs out of memory", "waits for a lock", "loses its lease", "reports an old version", "starts more slowly than before")
    steps = ("read its events first", "compare the limits with the last week", "drain the node and wait for the pods", "look for a failed probe in the logs", "check who holds the volume", "roll back to the revision before", "write down the time and the exact message")
    out = []
    for _ in range(number):
        text = ""
        while len(text) < 1300:
            text += f"When {pick.choice(things)} {pick.choice(states)}, {pick.choice(steps)}, then {pick.choice(steps)} within {pick.randint(2, 59)} minutes. "
        out.append(text[:1300])
    return out


# ---- what the machine did meanwhile -------------------------------------------------------------------------------------
def text_of(path):
    try:
        return Path(path).read_text()
    except OSError:
        return ""


def table(path):
    return {k: int(v) for k, _, v in (line.partition(" ") for line in text_of(path).splitlines()) if v.strip().isdigit()}


def cpu_limit():
    """How many CPUs this container may use at once: its quota, else every CPU it sees."""
    quota, _, period = text_of("/sys/fs/cgroup/cpu.max").partition(" ")
    seen = len(os.sched_getaffinity(0))
    return min(seen, int(quota) / int(period)) if quota.isdigit() else seen


def memory_limit():
    most = text_of("/sys/fs/cgroup/memory.max").strip()
    return int(most) if most.isdigit() else None


def memory_free():
    """What a new program can get without anything being killed: within the container's limit and on the machine."""
    host = next((int(line.split()[1]) * 1024 for line in text_of("/proc/meminfo").splitlines() if line.startswith("MemAvailable:")), 0)
    most = memory_limit()
    if most is None:
        return host
    files = table("/sys/fs/cgroup/memory.stat")
    used = int(text_of("/sys/fs/cgroup/memory.current") or 0) - files.get("inactive_file", 0) - files.get("active_file", 0)
    return min(host, most - used)


def family(pid):
    """A process and everything it started."""
    parents = {}
    for entry in os.scandir("/proc"):
        if entry.name.isdigit():
            stat = text_of(f"/proc/{entry.name}/stat")
            if stat:
                parents.setdefault(int(stat.rpartition(")")[2].split()[1]), []).append(int(entry.name))
    out, todo = [], [pid]
    while todo:
        p = todo.pop()
        out.append(p)
        todo += parents.get(p, [])
    return out


def meter(pid):
    """Seconds of CPU since boot: this server's, everyone's, stolen by the host, lost to the quota. And what it read from disk."""
    own = disk = 0
    for p in family(pid):
        stat = text_of(f"/proc/{p}/stat").rpartition(")")[2].split()
        own += int(stat[11]) + int(stat[12]) if stat else 0
        disk += next((int(line.split()[1]) for line in text_of(f"/proc/{p}/io").splitlines() if line.startswith("read_bytes:")), 0)
    user, nice, system, _idle, _wait, irq, soft, steal = (int(n) for n in text_of("/proc/stat").split("\n")[0].split()[1:9])
    return {"own": own / TICK, "all": (user + nice + system + irq + soft) / TICK, "steal": steal / TICK,
            "throttled": table("/sys/fs/cgroup/cpu.stat").get("throttled_usec", 0) / 1e6, "disk": disk}


def peak_memory(pid):
    """The most memory that the process with the model had in RAM at once. The weights are part of it."""
    peaks = [int(line.split()[1]) / 1024 for p in family(pid) for line in text_of(f"/proc/{p}/status").splitlines() if line.startswith("VmHWM:")]
    return max(peaks, default=0)


# ---- Ollama --------------------------------------------------------------------------------------------------------------
def manifest(model):
    name, _, tag = model.partition(":")
    return STORE / "manifests/registry.ollama.ai/library" / name / tag


def files_of(model):
    m = json.loads(manifest(model).read_text())
    return [(STORE / "blobs" / layer["digest"].replace(":", "-"), layer["size"]) for layer in (m["config"], *m["layers"])]


def needs(model):
    """The memory a model may take: its files and a third more, and 600 MiB for its context and Ollama itself."""
    return sum(size for _, size in files_of(model)) * 4 // 3 + 600 * MIB


def check_models(models):
    for model in models:
        if not manifest(model).is_file():
            sys.exit(f"{model} is not in {STORE}")
        found = hashlib.sha256(manifest(model).read_bytes()).hexdigest()
        if found != WEIGHTS[model]:
            sys.exit(f"{model} has other weights than this test is about: {found[:12]}, not {WEIGHTS[model][:12]}")
    most, free = max(needs(m) for m in models), memory_free()
    if free < most:
        sys.exit(f"The largest model may take {most // MIB} MiB and only {free // MIB} MiB are free. Close programs on the desktop and start the test again.")


def forget(model):
    """Takes the model's files out of the page cache, so that a load reads them from the disk."""
    for path, _ in files_of(model):
        with path.open("rb") as f:
            os.posix_fadvise(f.fileno(), 0, 0, os.POSIX_FADV_DONTNEED)


def borrow(folder):
    """A model folder that Ollama may write to: copies of the small manifests and links to the files that they name."""
    if (STORE / "manifests").is_dir():
        shutil.copytree(STORE / "manifests", Path(folder, "manifests"), copy_function=shutil.copyfile)
        os.mkdir(Path(folder, "blobs"))
        for path in (STORE / "blobs").iterdir():
            Path(folder, "blobs", path.name).symlink_to(path)


class Server:
    """An Ollama of its own for one model in one round, so that nothing of the model before is left."""

    def __init__(self, command, threads):
        self.command, self.threads = command, threads

    def __enter__(self):
        with socket.socket() as s:
            s.bind(("127.0.0.1", 0))
            self.port = s.getsockname()[1]
        self.log = tempfile.TemporaryFile()
        self.models = tempfile.TemporaryDirectory()
        borrow(self.models.name)
        env = {**os.environ, "OLLAMA_HOST": f"127.0.0.1:{self.port}", "OLLAMA_MODELS": self.models.name, "OLLAMA_NOPRUNE": "1", "OLLAMA_NO_CLOUD": "1", "OLLAMA_KEEP_ALIVE": "-1",
               "OLLAMA_MAX_LOADED_MODELS": "1", "OLLAMA_NUM_PARALLEL": "1", "OLLAMA_CONTEXT_LENGTH": str(CONTEXT)}
        self.process = subprocess.Popen([*self.command, "serve"], env=env, stdin=subprocess.DEVNULL, stdout=self.log, stderr=self.log, start_new_session=True)
        end = time.monotonic() + 60
        while True:
            try:
                self.ask("GET", "/api/version")
                return self
            except OSError:
                if self.process.poll() is not None or time.monotonic() > end:
                    self.__exit__()
                    sys.exit(f"Ollama did not start: {self.said()}")
                time.sleep(0.1)

    def __exit__(self, *_):
        for sig in (signal.SIGTERM, signal.SIGKILL):
            for p in family(self.process.pid):
                try:
                    os.kill(p, sig)
                except OSError:
                    pass
            try:
                self.process.wait(20)
                break
            except subprocess.TimeoutExpired:
                pass
        self.models.cleanup()

    def said(self):
        self.log.seek(0)
        return self.log.read().decode(errors="replace")[-1500:]

    def lines(self, method, path, body=None):
        c = http.client.HTTPConnection("127.0.0.1", self.port, timeout=900)
        try:
            c.request(method, path, None if body is None else json.dumps(body), {"Content-Type": "application/json"})
            r = c.getresponse()
            if r.status != 200:
                sys.exit(f"{path} answered {r.status}: {r.read().decode(errors='replace')[:500]}\n{self.said()}")
            for line in r:
                if line.strip():
                    yield json.loads(line)
        finally:
            c.close()

    def ask(self, method, path, body=None):
        return list(self.lines(method, path, body))[-1]

    def embed(self, model, texts):
        got = self.ask("POST", "/api/embed", {"model": model, "input": texts, "truncate": False, "options": {"num_ctx": CONTEXT, "num_thread": self.threads}})
        if len(got["embeddings"]) != len(texts):
            sys.exit(f"{model} gave {len(got['embeddings'])} vectors for {len(texts)} texts")
        return got

    def write(self, model, prompt, tokens):
        """The last line of the answer, and the seconds until its first word, a thinking model's thoughts included."""
        start, first, last = time.monotonic(), None, {}
        for last in self.lines("POST", "/api/generate", {"model": model, "prompt": prompt, "stream": True,
                                                         "options": {"num_ctx": CONTEXT, "num_thread": self.threads, "num_predict": tokens, "temperature": 0, "seed": 1}}):
            if first is None and (last.get("response") or last.get("thinking")):
                first = time.monotonic() - start
        if first is None or last.get("eval_count") != tokens:
            sys.exit(f"{model} wrote {last.get('eval_count')} tokens, not {tokens}, so its speed can't be compared")
        return last, first


# ---- the trials ----------------------------------------------------------------------------------------------------------
def one_model(server, model, number, sizes):
    """Every trial of one model in one round."""
    pid, rows = server.process.pid, []

    def timed(what, trial, act):
        """act() returns what Ollama said, and the numbers that only that kind of trial has."""
        before, start = meter(pid), time.monotonic()
        got, extra = act()
        seconds, after = time.monotonic() - start, meter(pid)
        own = after["own"] - before["own"]
        row = {"round": number, "model": model, "what": what, "trial": trial, "seconds": seconds, "tokens_in": got.get("prompt_eval_count", 0), "tokens_out": got.get("eval_count", 0),
               "first_token_s": "", "tokens_per_s": "", "own_cpu_s": own, "other_cpu_s": max(0, after["all"] - before["all"] - own), "steal_s": after["steal"] - before["steal"],
               "throttled_s": after["throttled"] - before["throttled"], "memory_mib": peak_memory(pid), "disk_mib": (after["disk"] - before["disk"]) / MIB, **extra}
        rows.append([f"{row[c]:.3f}" if isinstance(row[c], float) else row[c] for c in COLUMNS])

    def load():
        got = server.embed(model, ["warm"]) if model == EMBEDDER else server.write(model, "Say hello, then count from one to two hundred in words.", 8)[0]
        return {}, {"seconds": got["load_duration"] / 1e9}

    timed("load", 1, load)
    if model == EMBEDDER:
        server.embed(model, ["The first text after a load, not timed."])
        for trial in range(1, sizes["queries"] + 1):
            timed("query", trial, lambda: (server.embed(model, [QUESTIONS[trial - 1]]), {}))
        texts = chunks(sizes["chunks"])
        timed("batch", 1, lambda: (server.embed(model, texts), {}))
    else:
        for trial in range(0, sizes["answers"] + 1):  # trial 0 warms up
            # Another first word each time: Ollama keeps the start of the prompt before, and would skip reading it.
            prompt = f"{('First', 'Second', 'Third')[trial % 3]} report of round {number}. {NOTE} Write a detailed incident review of at least 600 words, with a timeline, the causes and what to change."

            def answer():
                last, first = server.write(model, prompt, sizes["tokens"])
                return last, {"first_token_s": first, "tokens_per_s": last["eval_count"] / (last["eval_duration"] / 1e9)}
            if trial:
                timed("answer", trial, answer)
            else:
                answer()
    return rows


def trials(command, threads, rounds, sizes, cold=True):
    rows = []
    for number in range(1, rounds + 1):
        order = (EMBEDDER, *WRITERS)
        for model in order if number % 2 else reversed(order):
            if cold:
                if memory_free() < needs(model):
                    sys.exit(f"Not enough free memory for {model} any more. Close programs on the desktop and start the test again.")
                forget(model)
            with Server(command, threads) as server:
                rows += one_model(server, model, number, sizes)
            print(f"round {number} of {rounds}: {model} done", flush=True)
    return rows


FULL = {"queries": QUERIES, "chunks": CHUNKS, "answers": ANSWERS, "tokens": TOKENS}


def threads_to_use():
    return max(1, int(cpu_limit()))


def environment():
    release = platform.freedesktop_os_release()
    cpu = next((line.partition(":")[2].strip() for line in text_of("/proc/cpuinfo").splitlines() if line.startswith("model name")), "unknown CPU")
    most = memory_limit()
    version = subprocess.run([OLLAMA, "--version"], capture_output=True, text=True, timeout=60, env={**os.environ, "OLLAMA_HOST": "127.0.0.1:9"}).stdout.split()
    return "\n".join([
        f"date: {time.strftime('%Y-%m-%d', time.gmtime())}", f"system: {release.get('PRETTY_NAME', 'Linux')}, {platform.machine()}, kernel {platform.release()}",
        f"cpu: {cpu}, {os.cpu_count()} vCPUs on the machine, {cpu_limit():g} for this test", f"memory limit: {f'{most // MIB} MiB' if most else 'none'}",
        f"ollama: {version[-1] if version else 'unknown'}, {threads_to_use()} threads, context {CONTEXT}, one request at a time, no GPU",
        *(f"model: {m}, manifest {WEIGHTS[m][:12]}, {sum(s for _, s in files_of(m)) / 1e6:.0f} MB on disk" for m in (EMBEDDER, *WRITERS)),
        f"trials: {ROUNDS} rounds, the order of the models turned round each time",
    ]) + "\n"


def save(out, rows):
    with (out / "trials.csv").open("w", newline="") as f:
        w = csv.writer(f, lineterminator="\n")
        w.writerow(COLUMNS)
        w.writerows(rows)


def run(out):
    check_models((EMBEDDER, *WRITERS))
    out.mkdir(parents=True, exist_ok=True)
    (out / "environment.txt").write_text(environment())
    save(out, trials([OLLAMA], threads_to_use(), ROUNDS, FULL))


# ---- the report ----------------------------------------------------------------------------------------------------------
def read(folder):
    with (folder / "trials.csv").open(newline="") as f:
        return list(csv.DictReader(f))


def middle(values, digits=2):
    """The middle value, with the lowest and the highest."""
    v = sorted(float(x) for x in values)
    return f"{statistics.median(v):.{digits}f} ({v[0]:.{digits}f} to {v[-1]:.{digits}f}, {len(v)} trials)" if v else "no data"


def report(folder):
    rows = read(folder)
    out = [(folder / "environment.txt").read_text().strip(), "", "Middle value (lowest to highest, number of trials)"]

    def these(model, what):
        return [r for r in rows if (r["model"], r["what"]) == (model, what)]

    def line(name, value):
        out.append(f"  {name:<34} {value}")

    batch, query = these(EMBEDDER, "batch"), these(EMBEDDER, "query")
    if batch and query:
        size = round(statistics.median(int(r["tokens_in"]) for r in batch) / CHUNKS)
        out += ["", f"{EMBEDDER}, texts of 1,300 characters, about {size} tokens"]
        line("load, files not in memory, s", middle(r["seconds"] for r in these(EMBEDDER, "load")))
        line("one warm question, ms", middle((1000 * float(r["seconds"]) for r in query), 0))
        line(f"batch of {CHUNKS} texts, s", middle((r["seconds"] for r in batch), 1))
        line("texts per second", middle(CHUNKS / float(r["seconds"]) for r in batch))
        line("tokens per second", middle((int(r["tokens_in"]) / float(r["seconds"]) for r in batch), 0))
        line("CPUs busy in the batch", middle(float(r["own_cpu_s"]) / float(r["seconds"]) for r in batch))
        line("peak memory, MiB", middle((r["memory_mib"] for r in batch), 0))
    for model in WRITERS:
        answers = these(model, "answer")
        if answers:
            out += ["", f"{model}, {answers[0]['tokens_in']} tokens in, {answers[0]['tokens_out']} out"]
            line("load, files not in memory, s", middle(r["seconds"] for r in these(model, "load")))
            line("tokens per second", middle((r["tokens_per_s"] for r in answers), 1))
            line("time to first token, s", middle(r["first_token_s"] for r in answers))
            line("peak memory, MiB", middle((r["memory_mib"] for r in answers), 0))
    timed = [r for r in rows if r["what"] in ("batch", "answer")]
    out += ["", "What else took CPU during the batches and answers, in CPUs"]
    for name, column in (("other programs on the machine", "other_cpu_s"), ("taken by the host (steal)", "steal_s")):
        line(name, middle(float(r[column]) / float(r["seconds"]) for r in timed))
    line("held back by the CPU limit, s", middle(r["throttled_s"] for r in timed))
    out += ["", "Raw files (SHA-256)"]
    out += [f"  {name:<13} {hashlib.sha256((folder / name).read_bytes()).hexdigest()}" for name in RAW]
    out += ["", "One container with a CPU limit on one shared server. Not the speed of the whole server, and not comparable with",
            "another machine that had more CPUs to use."]
    return "\n".join(out) + "\n"


def show(folder, name):
    text = (folder / name).read_text()
    if len(text) > LIMIT:
        sys.exit(f"{name} has {len(text)} characters; the lab desktop would cut it")
    print(text, end="")


# ---- checks of this program ----------------------------------------------------------------------------------------------
def expect(rows, rounds, sizes):
    count = {}
    for r in rows:
        d = dict(zip(COLUMNS, r))
        count[d["model"], d["what"]] = count.get((d["model"], d["what"]), 0) + 1
        assert float(d["seconds"]) > 0 and float(d["memory_mib"]) > 0, d
        assert d["what"] != "answer" or (int(d["tokens_out"]) == sizes["tokens"] and 0 < float(d["first_token_s"]) <= float(d["seconds"]) and float(d["tokens_per_s"]) > 0), d
        assert d["what"] != "batch" or int(d["tokens_in"]) > sizes["chunks"], d
    assert count == {(EMBEDDER, "load"): rounds, (EMBEDDER, "query"): rounds * sizes["queries"], (EMBEDDER, "batch"): rounds,
                     **{(m, "load"): rounds for m in WRITERS}, **{(m, "answer"): rounds * sizes["answers"] for m in WRITERS}}, count


def selftest():
    assert len(chunks(32)) == len(set(chunks(32))) == 32 and all(len(c) == 1300 for c in chunks(32)) and chunks(2) == chunks(32)[:2]
    assert middle(["3", "1", "2"]) == "2.00 (1.00 to 3.00, 3 trials)"
    sizes = {"queries": 2, "chunks": 3, "answers": 2, "tokens": 5}
    rows = trials([sys.executable, str(HERE / "pretend.py")], 2, 2, sizes, cold=False)
    expect(rows, 2, sizes)
    with tempfile.TemporaryDirectory() as tmp:
        out = Path(tmp)
        save(out, rows)
        (out / "environment.txt").write_text("a check\n")
        assert "qwen3:1.7b, 40 tokens in, 5 out" in report(out), report(out)
    print("The program works with a pretend Ollama. No result was recorded.")


def attempt():
    """The real Ollama and models, in a short round. For a machine that is not the lab desktop."""
    check_models((EMBEDDER, *WRITERS))
    sizes = {"queries": 2, "chunks": 4, "answers": 2, "tokens": 16}
    print(f"{threads_to_use()} threads")
    environment()
    rows = trials([OLLAMA], threads_to_use(), 1, sizes)
    expect(rows, 1, sizes)
    loads = [dict(zip(COLUMNS, r)) for r in rows if r[2] == "load"]
    assert all(float(r["disk_mib"]) > 50 for r in loads), f"a load read nothing from the disk: {[(r['model'], r['disk_mib']) for r in loads]}"
    print("The program works with the real Ollama and all five models. No result was recorded.")


if __name__ == "__main__":
    args = sys.argv[1:]
    if args[:1] == ["run"] and len(args) == 2:
        run(Path(args[1]))
    elif args[:1] == ["show"] and len(args) == 3 and args[2] in (*RAW, "environment.txt"):
        show(Path(args[1]), args[2])
    elif args[:1] == ["recompute"] and len(args) == 2:
        print(report(Path(args[1])), end="")
    elif args == ["selftest"]:
        selftest()
    elif args == ["try"]:
        attempt()
    else:
        sys.exit(__doc__)
