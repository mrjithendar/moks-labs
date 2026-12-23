"""Holds the labs to TEMPLATE.md: no result without its raw data, and no run that the README doesn't mention.

Run it from the top: python3 checks/results.py. It looks at every folder with a made-up/ folder, which is the mark of a
lab in this format; older labs keep their own checks. `python3 checks/results.py --test` tries it on good and bad labs.
"""
import hashlib
import re
import subprocess
import sys
import tempfile
from pathlib import Path

PARTS = ("## Method", "## Raw files", "## Not tested", "## Repeat it", "## Changes")
NOT_RUN = "**Status:** not run yet."
NOT_RECORDED = "**Status:** run, but no result is recorded here yet."
DAY = re.compile(r"20\d\d-[01]\d-[0-3]\d(-\d)?")  # a second run on one day ends in -2


def recomputes(lab, folder):
    r = subprocess.run([sys.executable, "-B", "test.py", "recompute", str(folder.relative_to(lab))], cwd=lab, capture_output=True, text=True, timeout=120)
    return r.returncode == 0 and r.stdout == (folder / "report.txt").read_text()


def sums(folder):
    """What is wrong with SHA256SUMS: it must list every other file, with the right checksum."""
    listed = dict(reversed(line.split(maxsplit=1)) for line in (folder / "SHA256SUMS").read_text().splitlines())
    there = {f.relative_to(folder).as_posix(): hashlib.sha256(f.read_bytes()).hexdigest() for f in folder.rglob("*") if f.is_file() and f.name != "SHA256SUMS"}
    return sorted(name for name in {*listed, *there} if listed.get(name) != there.get(name))


def problems(lab):
    readme = (lab / "README.md").read_text() if (lab / "README.md").is_file() else ""
    for part in PARTS:
        if f"\n{part}\n" not in readme:
            yield f"README.md has no part {part}"
    missing = [name for name in ("lab.json", "test.py", "made-up/environment.txt", "made-up/report.txt") if not (lab / name).is_file()]
    yield from (f"{name} is missing" for name in missing)
    if missing:
        return
    if not (lab / "made-up/environment.txt").read_text().startswith("MADE-UP NUMBERS"):
        yield "made-up/environment.txt doesn't start with MADE-UP NUMBERS"
    runs = sorted(f for f in (lab / "results").iterdir() if f.is_dir()) if (lab / "results").is_dir() else []
    if (NOT_RUN in readme or NOT_RECORDED in readme) == bool(runs):
        yield "the status says that there is no result, but there are results" if runs else f"there are no results, so the status has to say: {NOT_RUN} (or, after a run: {NOT_RECORDED})"
    for folder in [lab / "made-up", *runs]:
        name = folder.relative_to(lab).as_posix()
        if folder in runs:
            if not DAY.fullmatch(folder.name):
                yield f"{name} is not named after the day of the run"
            if f"{name}/report.txt" not in readme:
                yield f"README.md doesn't link {name}/report.txt"
            absent = [f for f in ("environment.txt", "report.txt", "SHA256SUMS") if not (folder / f).is_file()]
            if absent:
                yield f"{name} has no {', '.join(absent)}"
                continue
            if (folder / "environment.txt").read_text().startswith("MADE-UP"):
                yield f"{name} holds made-up numbers"
            for f in sums(folder):
                yield f"{name}/{f} doesn't match SHA256SUMS"
        if not recomputes(lab, folder):
            yield f"{name}/report.txt doesn't follow from the raw files"


def try_it():
    """A good lab passes, and each way to break it is caught."""
    def lab(base, name, run=True, change=lambda folder: None):
        folder = base / name
        for d in ("made-up", *(("results/2026-12-23",) if run else ())):
            (folder / d).mkdir(parents=True)
            (folder / d / "raw.csv").write_text("a\n1\n")
            (folder / d / "environment.txt").write_text("MADE-UP NUMBERS\n" if d == "made-up" else "date: 2026-12-23\n")
            (folder / d / "report.txt").write_text("a\n1\n")
            if d != "made-up":
                (folder / d / "SHA256SUMS").write_text("".join(f"{hashlib.sha256((folder / d / f).read_bytes()).hexdigest()}  {f}\n" for f in ("raw.csv", "environment.txt", "report.txt")))
        (folder / "test.py").write_text("import sys\nprint(open(sys.argv[2] + '/raw.csv').read(), end='')\n")
        (folder / "lab.json").write_text("{}")
        status = "**Status:** run on 2026-12-23, see [the results](results/2026-12-23/report.txt)." if run else NOT_RUN
        (folder / "README.md").write_text(f"# A lab\n\n{status}\n\n" + "\n\n".join(PARTS) + "\n")
        change(folder)
        return list(problems(folder))

    def edit(name, old, new):
        return lambda folder: (folder / name).write_text((folder / name).read_text().replace(old, new))

    day = "results/2026-12-23"
    with tempfile.TemporaryDirectory() as tmp:
        base = Path(tmp)
        for name, run in (("ran", True), ("waits", False)):
            assert lab(base, name, run) == [], name
        bad = {
            "raw data changed": edit(f"{day}/raw.csv", "1", "2"),
            "report changed": edit(f"{day}/report.txt", "1", "2"),
            "no checksums": lambda f: (f / day / "SHA256SUMS").unlink(),
            "a file that isn't listed": lambda f: (f / day / "more.csv").write_text(""),
            "made-up numbers as a result": edit(f"{day}/environment.txt", "date", "MADE-UP"),
            "a run that isn't mentioned": edit("README.md", day, "elsewhere"),
            "still says not run": edit("README.md", "**Status:** run on 2026-12-23", NOT_RUN),
            "not a day": lambda f: (f / day).rename(f / "results/latest"),
            "no limits": edit("README.md", "## Not tested", ""),
        }
        for name, change in bad.items():
            assert lab(base, name, change=change), f"not caught: {name}"
        assert lab(base, "claims a run", False, edit("README.md", NOT_RUN, "**Status:** run."))
    print(f"2 good labs passed, {len(bad) + 1} bad ones caught")


def main(args):
    if args == ["--test"]:
        return try_it()
    labs = sorted(f.parent for f in Path(".").glob("*/made-up") if f.is_dir())
    found = [f"{lab}: {p}" for lab in labs for p in problems(lab)]
    print("\n".join(found) if found else f"{len(labs)} labs in this format, nothing found")
    return sys.exit(bool(found))


if __name__ == "__main__":
    main(sys.argv[1:])
