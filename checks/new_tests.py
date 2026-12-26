"""Holds the tests for new articles to their shape: python3 checks/new_tests.py [BASE], from the top.

One flat folder a test, named after its id, small enough to read, with known tools and at most ten minutes. A test in
articles/ has its own program and runs in the closed box. A test in emulated/ has none: it is steps.json and manifests for
the emulated Kubernetes, beside exact copies of the shared files, and steps.py says what the steps may hold.

With BASE and HEAD_REF=test/<id> in the environment, the pull request may change nothing but that test's folder. Such a pull
request is merged once every check passes, so a check, a workflow or another test must never come along with it.
"""
import json
import os
import re
import subprocess
import sys
from pathlib import Path

import steps

TOOLS = {"bash", "dash", "python3", "jq", "yq", "curl", "git", "tar", "gzip", "openssl", "lsof", "sqlite3", "make", "shellcheck",
         *json.loads(Path(__file__).with_name("tools.json").read_text())}
NAME = re.compile(r"[a-z0-9][a-z0-9_-]{0,40}\.(?:py|sh|mjs|js|json|txt|csv|yaml|yml|tf|go|sql|md)|README\.md")
FILES, SIZE, LONGEST = 8, 60_000, 10
FOLDERS = ("articles", "emulated")
EMULATED = {"needs": ["kubectl", "openssl"], "run": [["python3", "steps.py"]]}
TITLE = "on an emulated Kubernetes"  # readers see the title, so it says what the test ran on


def shape(folder, emulated=False):
    entries = sorted(folder.iterdir())
    for f in entries:
        if f.is_symlink() or not f.is_file() or not NAME.fullmatch(f.name):
            yield f"{f}: not an allowed file"
        elif f.stat().st_size > SIZE:
            yield f"{f}: larger than {SIZE} bytes"
    own = [f for f in entries if not (emulated and f.name in steps.SHARED)]
    if len(own) > FILES:
        yield f"{folder}: more than {FILES} files"
    if not (folder / "lab.json").is_file():
        yield f"{folder}: has no lab.json"
        return
    test = json.loads((folder / "lab.json").read_text())
    if test.get("id") != folder.name:
        yield f"{folder}: the id is not the folder's name"
    if not isinstance(test.get("timeout_minutes"), int) or test["timeout_minutes"] > LONGEST:
        yield f"{folder}: may take longer than {LONGEST} minutes"
    if len(test.get("articles", [])) != 1:
        yield f"{folder}: is not for one article"
    for need in test.get("needs", []):
        if need not in TOOLS:
            yield f"{folder}: {need} is not a tool that this machine and the desktop both have"
    if emulated:
        yield from (f"{folder}: {p}" for p in only_steps(folder, test))


def only_steps(folder, test):
    """A test in emulated/ runs outside the closed box, so nothing in it may be a program of its own."""
    for name in steps.SHARED:
        if not (folder / name).is_file() or (folder / name).read_bytes() != Path(__file__).with_name(name).read_bytes():
            yield f"{name} is not an exact copy of checks/{name}"
    for key, value in EMULATED.items():
        if test.get(key) != value:
            yield f"{key} is not {json.dumps(value)}"
    if not str(test.get("title", "")).endswith(TITLE):
        yield f'the title does not end with "{TITLE}"'
    if not any(f.suffix in (".py", ".sh", ".js", ".mjs", ".go", ".tf", ".sql") and f.name not in steps.SHARED for f in folder.iterdir()):
        yield from steps.problems(folder)
    else:
        yield "has a program of its own"


def outside(changed, ref):
    own = tuple(f"{folder}/{ref.removeprefix('test/')}/" for folder in FOLDERS)
    return [f"{name}: not in {' or '.join(own)}, the only folder this pull request may change" for name in changed if not name.startswith(own)]


def main(args):
    tests = [f for folder in FOLDERS if Path(folder).is_dir() for f in sorted(Path(folder).iterdir())]
    found = [p for f in tests for p in (shape(f, f.parts[0] == "emulated") if f.is_dir() else [f"{f}: not a test's folder"])]
    ref = os.environ.get("HEAD_REF", "")
    if args and ref.startswith("test/"):
        changed = subprocess.run(["git", "diff", "--name-only", "--no-renames", "-z", f"{args[0]}...HEAD"], capture_output=True, text=True, check=True).stdout
        found += outside([c for c in changed.split("\0") if c], ref)
    print("\n".join(found) if found else f"{len(tests)} tests for new articles, nothing found")
    return bool(found)


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
