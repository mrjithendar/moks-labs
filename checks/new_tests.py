"""Holds the tests in articles/ to their shape: python3 checks/new_tests.py [BASE], from the top.

One flat folder a test, named after its id, small enough to read, with known tools and at most ten minutes. With BASE and
HEAD_REF=test/<id> in the environment, the pull request may change nothing but articles/<id>/. Such a pull request is merged
once every check passes, so a check, a workflow or another test must never come along with it.
"""
import json
import os
import re
import subprocess
import sys
from pathlib import Path

TOOLS = {"bash", "dash", "python3", "jq", "yq", "curl", "git", "tar", "gzip", "openssl", "lsof", "sqlite3", "make", "shellcheck",
         *json.loads(Path(__file__).with_name("tools.json").read_text())}
NAME = re.compile(r"[a-z0-9][a-z0-9_-]{0,40}\.(?:py|sh|mjs|js|json|txt|csv|yaml|yml|tf|go|sql|md)|README\.md")
FILES, SIZE, LONGEST = 8, 60_000, 10


def shape(folder):
    entries = sorted(folder.iterdir())
    for f in entries:
        if f.is_symlink() or not f.is_file() or not NAME.fullmatch(f.name):
            yield f"{f}: not an allowed file"
        elif f.stat().st_size > SIZE:
            yield f"{f}: larger than {SIZE} bytes"
    if len(entries) > FILES:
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


def outside(changed, ref):
    own = f"articles/{ref.removeprefix('test/')}/"
    return [f"{name}: not in {own}, the only folder this pull request may change" for name in changed if not name.startswith(own)]


def main(args):
    folder = Path("articles")
    found = [p for f in sorted(folder.iterdir()) for p in (shape(f) if f.is_dir() else [f"{f}: not a test's folder"])] if folder.is_dir() else []
    ref = os.environ.get("HEAD_REF", "")
    if args and ref.startswith("test/"):
        changed = subprocess.run(["git", "diff", "--name-only", "--no-renames", "-z", f"{args[0]}...HEAD"], capture_output=True, text=True, check=True).stdout
        found += outside([c for c in changed.split("\0") if c], ref)
    print("\n".join(found) if found else f"{len(list(folder.iterdir())) if folder.is_dir() else 0} tests for new articles, nothing found")
    return bool(found)


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
