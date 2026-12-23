"""OpenTofu and Terraform on the same configurations: are the plans equal, and can each go on from the other's state?

  python3 test.py run DIR         every trial; writes the raw files and environment.txt to DIR
  python3 test.py show DIR FILE   prints one raw file (with 1/2 or 2/2 behind it: the first or second half of its lines)
  python3 test.py recompute DIR   prints the report, from the files in DIR only
  python3 test.py selftest        a quick check of this program; prints no result

Only terraform_data is used, which is built into both tools. No provider, account or network: a CLI configuration that
knows one empty folder of providers makes any download fail. Standard library only.
"""
import csv
import hashlib
import json
import os
import platform
import shutil
import subprocess
import sys
import tempfile
import time
from pathlib import Path

HERE = Path(__file__).resolve().parent
TOOLS = ("terraform", "tofu")
CASES = ("chain", "count", "for-each", "replace", "ignore-changes")
STEPS = ("create", "change", "rollback", "destroy")
# The article's own constraint first; the others tell the two version numbers apart.
CONSTRAINTS = (">= 1.10, < 2.0", ">= 1.14", "< 1.14", "~> 1.13.0")
VERSION_FILES = {"required_version": "main.tf", "required_version .tofu": "main.tofu"}
TRIALS = 3
FILES = {
    "parity.csv": ("trial", "tool", "case", "step", "exit", "plan", "actions", "ms"),
    "state.csv": ("trial", "check", "case", "writer", "reader", "exit", "actions", "state_before", "state_after"),
}
LIMIT = 19_000  # the lab desktop keeps the last 20,000 characters of each command


class Broken(Exception):
    """This program or a tool didn't do what a trial needs, so there is nothing to compare."""


class Tool:
    def __init__(self, name, base):
        self.name = name
        config = base / "cli.tfrc"
        (base / "no-providers").mkdir(exist_ok=True)
        config.write_text(f'provider_installation {{\n  filesystem_mirror {{\n    path = "{base / "no-providers"}"\n  }}\n}}\n')
        self.env = {**os.environ, "TF_CLI_CONFIG_FILE": str(config), "TF_IN_AUTOMATION": "1", "CHECKPOINT_DISABLE": "1", "TF_INPUT": "0"}

    def __call__(self, folder, *args, ok=(0,)):
        r = subprocess.run([self.name, *args], cwd=folder, env=self.env, capture_output=True, text=True, timeout=300)
        if ok is not None and r.returncode not in ok:
            raise Broken(f"{self.name} {' '.join(args)} ended with {r.returncode}: {(r.stderr or r.stdout).strip()[-500:]}")
        return r

    def version(self, folder):
        return json.loads(self(folder, "version", "-json").stdout)["terraform_version"]

    def plan(self, folder, size, *extra):
        """The plan for this size: exit code (0 nothing to do, 2 changes), its normalized form, and the milliseconds."""
        start = time.monotonic()
        code = self(folder, "plan", "-no-color", "-detailed-exitcode", "-out=plan", f"-var=size={size}", *extra, ok=(0, 2)).returncode
        ms = round((time.monotonic() - start) * 1000)
        return code, normalize(json.loads(self(folder, "show", "-json", "plan").stdout)), ms

    def apply(self, folder):
        self(folder, "apply", "-no-color", "plan")


def without_id(value):
    """terraform_data's id is random, so it can't be compared."""
    return {k: v for k, v in value.items() if k != "id"} if isinstance(value, dict) else value


def normalize(plan):
    """What a plan would do, in an order of its own and without random ids."""
    resources = []
    for r in plan.get("resource_changes", []):
        c = r["change"]
        resources.append({"address": r["address"], "actions": c["actions"], "reason": r.get("action_reason", ""), "before": without_id(c.get("before")),
                          "after": without_id(c.get("after")), "unknown": without_id(c.get("after_unknown")), "replace": c.get("replace_paths", [])})
    outputs = {name: {k: o.get(k) for k in ("actions", "before", "after")} for name, o in sorted(plan.get("output_changes", {}).items())}
    return {"resources": sorted(resources, key=lambda r: r["address"]), "outputs": outputs}


def null_only(a, b):
    """The attributes that one plan has as null and the other doesn't have, or None if the plans differ in more than that."""
    if a == b:
        return set()
    if not (isinstance(a, dict) and isinstance(b, dict)) or a["outputs"] != b["outputs"] or len(a["resources"]) != len(b["resources"]):
        return None
    names = set()
    for x, y in zip(a["resources"], b["resources"]):
        if any(x[k] != y[k] for k in x if k not in ("before", "after")):
            return None
        for one, other in ((x["before"], y["before"]), (x["after"], y["after"])):
            if not (isinstance(one, dict) and isinstance(other, dict)):
                if one != other:
                    return None
                continue
            if any(one[k] != other[k] for k in one.keys() & other.keys()) or any({**one, **other}[k] is not None for k in one.keys() ^ other.keys()):
                return None
            names |= one.keys() ^ other.keys()
    return names


def digest(value):
    return hashlib.sha256(json.dumps(value, sort_keys=True).encode()).hexdigest()[:12]


def actions(plan):
    """For example "2 create, 1 delete+create"."""
    counts = {}
    for r in plan["resources"]:
        name = "+".join(r["actions"])
        counts[name] = counts.get(name, 0) + 1
    return ", ".join(f"{n} {name}" for name, n in sorted(counts.items())) or "none"


def state_of(folder):
    f = folder / "terraform.tfstate"
    return hashlib.sha256(f.read_bytes()).hexdigest()[:12] if f.exists() else "none"


def fresh(base, case, tool):
    folder = Path(tempfile.mkdtemp(dir=base))
    shutil.copy(HERE / "cases" / case / "main.tf", folder)
    tool(folder, "init", "-no-color")
    return folder


def parity(base, tool, case, trial, plans):
    """One life of a configuration with one tool: create, change, roll back, destroy."""
    folder = fresh(base, case, tool)
    for step, size, extra in (("create", 2, ()), ("change", 4, ()), ("rollback", 2, ()), ("destroy", 2, ("-destroy",))):
        code, plan, ms = tool.plan(folder, size, *extra)
        plans.setdefault((case, step, digest(plan)), plan)
        yield (trial, tool.name, case, step, code, digest(plan), actions(plan), ms)
        tool.apply(folder)


def handover(base, writer, reader, case, trial):
    """The writer creates, the reader takes over, changes, and the writer rolls back."""
    folder = fresh(base, case, writer)
    writer.plan(folder, 2)
    writer.apply(folder)

    def row(check, who_wrote, who_reads, code, plan, before):
        return (trial, check, case, who_wrote.name, who_reads.name, code, actions(plan) if plan else "", before, state_of(folder))

    before = state_of(folder)
    reader(folder, "init", "-no-color")
    code, plan, _ = reader.plan(folder, 2)
    yield row("unchanged", writer, reader, code, plan, before)  # 0 and no action: it reads the state as it is
    before = state_of(folder)
    code, plan, _ = reader.plan(folder, 4)
    reader.apply(folder)
    yield row("changed", writer, reader, code, plan, before)
    before = state_of(folder)
    writer(folder, "init", "-no-color")
    r = writer(folder, "plan", "-no-color", "-detailed-exitcode", "-out=plan", "-var=size=4", ok=None)
    plan = normalize(json.loads(writer(folder, "show", "-json", "plan").stdout)) if r.returncode in (0, 2) else None
    yield row("back", reader, writer, r.returncode, plan, before)  # 1 would be a refusal, which is a result
    if plan is not None:
        before = state_of(folder)
        code, plan, _ = writer.plan(folder, 2)
        writer.apply(folder)
        yield row("rolled-back", reader, writer, code, plan, before)


def constraints(base, tool):
    """The same rule in a .tf file and in a .tofu file. OpenTofu since 1.12 reads it in a .tofu file only, Terraform in a .tf file only."""
    for check, name in VERSION_FILES.items():
        for text in CONSTRAINTS:
            folder = Path(tempfile.mkdtemp(dir=base))
            (folder / name).write_text((HERE / "cases/version/main.tf").read_text().replace("CONSTRAINT", text))
            code = tool(folder, "init", "-no-color", ok=None).returncode
            yield (1, check, text, "", tool.name, code, "accepted" if code == 0 else "refused", "", "")


def own_tests(base, tool):
    folder = fresh(base, "chain", tool)
    shutil.copy(HERE / "cases/chain/chain.tftest.hcl", folder)
    r = tool(folder, "test", "-no-color", ok=None)
    last = next((line for line in reversed(r.stdout.splitlines()) if "passed" in line), "no summary")
    yield (1, "test files", "chain", "", tool.name, r.returncode, last.strip()[:60], "", "")


def environment(base, tools):
    release = platform.freedesktop_os_release()
    lines = [f"date: {time.strftime('%Y-%m-%d', time.gmtime())}", f"system: {release.get('PRETTY_NAME', 'Linux')}, {platform.machine()}, {os.cpu_count()} CPUs seen"]
    return "\n".join([*lines, *(f"{t.name}: {t.version(base)}" for t in tools), f"trials: {TRIALS}"]) + "\n"


def write(out, name, rows):
    with (out / name).open("w", newline="") as f:
        w = csv.writer(f, lineterminator="\n")
        w.writerow(FILES[name])
        w.writerows(rows)


def run(out, cases=CASES, trials=TRIALS):
    out.mkdir(parents=True, exist_ok=True)
    rows, state, plans = [], [], {}
    with tempfile.TemporaryDirectory() as tmp:
        base = Path(tmp)
        tools = [Tool(name, base) for name in TOOLS]
        (out / "environment.txt").write_text(environment(base, tools))
        for trial in range(1, trials + 1):
            for case in cases:
                order = tools if trial % 2 else tools[::-1]
                for tool in order:
                    rows += parity(base, tool, case, trial, plans)
                for writer, reader in (order, order[::-1]):
                    state += handover(base, writer, reader, case, trial)
            print(f"trial {trial} of {trials} done", flush=True)
        for tool in tools:
            state += [*constraints(base, tool), *own_tests(base, tool)]
    write(out, "parity.csv", rows)
    write(out, "state.csv", state)
    (out / "plans.jsonl").write_text("".join(json.dumps({"case": c, "step": s, "plan": d, "does": p}, separators=(",", ":")) + "\n" for (c, s, d), p in plans.items()))


def read(folder, name):
    with (folder / name).open(newline="") as f:
        return list(csv.DictReader(f))


def report(folder):
    rows, state = read(folder, "parity.csv"), read(folder, "state.csv")
    full = {(p["case"], p["step"], p["plan"]): p["does"] for p in map(json.loads, (folder / "plans.jsonl").read_text().splitlines())}
    out = [(folder / "environment.txt").read_text().strip(), "", "Plans, compared step by step (terraform / tofu)"]
    same = steps = 0
    nulls = {}
    for case in dict.fromkeys(r["case"] for r in rows):
        for step in STEPS:
            seen = {t: sorted({(r["plan"], r["actions"], r["exit"]) for r in rows if (r["case"], r["step"], r["tool"]) == (case, step, t)}) for t in TOOLS}
            steps += 1
            one, other = (seen[t][0] if len(seen[t]) == 1 else None for t in TOOLS)
            equal = one is not None and one == other
            same += equal
            # The same actions and exit code, and the full plans differ only in attributes that are null in one and missing in the other.
            names = null_only(*(full.get((case, step, x[0])) for x in (one, other))) if one and other and not equal and one[1:] == other[1:] else None
            if names:
                nulls[case, step] = names
            does = " / ".join(" or ".join(a for _, a, _ in seen[t]) or "no data" for t in TOOLS)
            word = "same  " if equal else "same *" if names else "DIFFER"
            out.append(f"  {word}  {case:<15} {step:<9} {one[1] if equal or names else does}")
    out.append(f"  {same} of {steps} steps are the same in every trial")
    if nulls:
        out.append(f"  * {len(nulls)} more are the same apart from an attribute that is null in one tool's plan and missing in the other's: {', '.join(sorted(set().union(*nulls.values())))}")
    out += ["", "One tool on the state the other wrote"]
    for check, words, good in (
        ("unchanged", "plans no change on the other's state", lambda r: r["exit"] == "0" and r["state_before"] == r["state_after"]),
        ("changed", "changes and applies it", lambda r: r["exit"] == "2"),
        ("back", "the first tool then reads it again, no change", lambda r: r["exit"] == "0"),
        ("rolled-back", "the first tool rolls it back", lambda r: r["exit"] == "2"),
    ):
        for writer in TOOLS:
            mine = [r for r in state if r["check"] == check and r["writer"] == writer]
            if mine:
                out.append(f"  {sum(map(good, mine))} of {len(mine)}  state last written by {writer:<9}: {words}")
    for check, name in VERSION_FILES.items():
        mine = [r for r in state if r["check"] == check]
        if mine:  # a run from before 2026-12-23 has no .tofu file
            out += ["", f"required_version in a {Path(name).suffix} file (terraform / tofu)"]
        for text in dict.fromkeys(r["case"] for r in mine):
            got = {r["reader"]: r["actions"] for r in mine if r["case"] == text}
            out.append(f"  {text:<16} {got.get('terraform', 'no data')} / {got.get('tofu', 'no data')}")
    out.append("  A tool that doesn't read the rule in such a file accepts everything.")
    out += ["", "The same test file, without a mocked provider"]
    out += [f"  {r['reader']:<9} exit {r['exit']}: {r['actions']}" for r in state if r["check"] == "test files"]
    out += ["", "Raw files (SHA-256)"]
    out += [f"  {name:<12} {hashlib.sha256((folder / name).read_bytes()).hexdigest()}" for name in (*FILES, "plans.jsonl")]
    out += ["", "Not tested: providers, the lock file, remote state, locking, drift in real infrastructure, mocked providers."]
    return "\n".join(out) + "\n"


def show(folder, name, part="1/1"):
    lines = (folder / name).read_text().splitlines(keepends=True)
    number, of = map(int, part.split("/"))
    size = -(-len(lines) // of)
    text = "".join(lines[(number - 1) * size:number * size])
    if len(text) > LIMIT:
        sys.exit(f"{name} has {len(text)} characters; the lab desktop would cut it")
    print(text, end="")


def selftest():
    """Every case once, to see that the program works. Whether the tools agree is a result, so it isn't said here."""
    with tempfile.TemporaryDirectory() as tmp:
        out = Path(tmp) / "out"
        run(out, trials=1)
        rows, state = read(out, "parity.csv"), read(out, "state.csv")
        assert len(rows) == len(TOOLS) * len(CASES) * len(STEPS), rows
        assert {r["check"] for r in state} >= {"unchanged", "changed", "back", *VERSION_FILES, "test files"}, state
        assert all(r["plan"] and r["actions"] for r in rows), rows
        # A planted difference has to show.
        first = rows[0]
        first["plan"] = "0" * 12
        write(out, "parity.csv", [list(r.values()) for r in rows])
        assert "DIFFER" in report(out), "a planted difference was not reported"
        for name in FILES:
            show_length = len((out / name).read_text()) * TRIALS
            assert show_length < LIMIT, f"{name} would have about {show_length} characters"
        assert len((out / "plans.jsonl").read_text()) / 2 < LIMIT * 0.9, "plans.jsonl is too long to print in two halves"
    plan = {"resources": [{"address": "a", "actions": ["create"], "before": None, "after": {"input": 1}}], "outputs": {}}
    other = json.loads(json.dumps(plan))
    other["resources"][0]["after"]["extra"] = None
    assert null_only(plan, other) == {"extra"} and null_only(plan, plan) == set(), "a null attribute was not recognised"
    for change in ({"extra": 0}, {"input": 2}, {}):
        other["resources"][0]["after"] = change
        assert null_only(plan, other) is None, f"{change} passed as the same plan"
    print("The program works. No result was recorded.")


def main(args):
    match args:
        case ["run", out]:
            run(Path(out))
        case ["show", folder, name, *part] if name in (*FILES, "plans.jsonl") and len(part) < 2:
            show(Path(folder), name, *part)
        case ["recompute", folder]:
            print(report(Path(folder)), end="")
        case ["selftest"]:
            selftest()
        case _:
            sys.exit(__doc__)


if __name__ == "__main__":
    main(sys.argv[1:])
