"""Lists the tests that a throwaway GitHub machine can run, as JSON for the workflow: python3 checks/folders.py

Every folder with a lab.json counts, so a new test needs no change to the workflow. One that may take longer than ten
minutes, or that needs a tool the machine doesn't have, runs on the lab desktop only. Those are named on standard error,
so that a missing run is never mistaken for a passed one. A test in articles/ or emulated/ always runs here first.

With HEAD_REF=test/<id> in the environment, only that test is listed: checks/new_tests.py lets such a pull request
change nothing else, and a test that is broken on main must not hold up the tests for other articles.
"""
import glob
import json
import os
import shutil
import sys
from pathlib import Path

LONGEST = 10  # minutes
NEW = ("articles", "emulated")  # tests written for new articles: the workflow gets their tools
FETCHED = {"terraform", "aws-emulator"}  # the workflow gets them, against a published checksum or signature


def here(lab, new):
    """Why this test can't run on the GitHub machine, or None."""
    if new:  # nothing else runs these before the desktop does, so they never go untried: a missing tool fails the trial
        return None
    if lab["timeout_minutes"] > LONGEST:
        return f"may take {lab['timeout_minutes']} minutes"
    missing = [n for n in lab["needs"] if n not in FETCHED and not (glob.glob(n) if n.startswith("/") else shutil.which(n))]
    return f"needs {', '.join(missing)}" if missing else None


def main():
    run = []
    ref = os.environ.get("HEAD_REF", "")
    only = [f"{folder}/{ref.removeprefix('test/')}" for folder in NEW] if ref.startswith("test/") else None
    for manifest in sorted(Path().glob("**/lab.json")):
        if only and manifest.parent.as_posix() not in only:
            continue
        why = here(json.loads(manifest.read_text()), manifest.parts[0] in NEW)
        if why:
            print(f"On the lab desktop only: {manifest.parent}, {why}", file=sys.stderr)
        else:
            run.append(manifest.parent.as_posix())
    print(json.dumps(run))


if __name__ == "__main__":
    main()
