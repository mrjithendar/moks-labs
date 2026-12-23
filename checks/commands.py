"""Runs a lab's commands from its lab.json the way the lab desktop does, to see that they work from the first to the last.

  python3 checks/commands.py FOLDER

A fresh copy of the folder, a blank environment, an empty home, low priority, no input, and a stop at the first command
that fails. The desktop keeps 20,000 characters of each command, so a longer output fails here too. The output is a
result, so only its length is printed, unless the command fails. Nothing is recorded. Standard library only.
"""
import json
import shutil
import subprocess
import sys
import tempfile
import time
from pathlib import Path

KEPT = 20_000


def main(folder):
    lab = json.loads((folder / "lab.json").read_text())
    with tempfile.TemporaryDirectory() as tmp:
        work = Path(tmp)
        for name in ("home", "tmp"):
            (work / name).mkdir()
        shutil.copytree(folder, work / "test")
        env = {"PATH": "/usr/local/bin:/usr/bin:/bin", "HOME": str(work / "home"), "TMPDIR": str(work / "tmp"), "LANG": "C.UTF-8"}
        for command in lab["run"]:
            start = time.monotonic()
            r = subprocess.run(["nice", "-n", "10", *command], cwd=work / "test", env=env, stdin=subprocess.DEVNULL, stdout=subprocess.PIPE,
                               stderr=subprocess.STDOUT, timeout=lab["timeout_minutes"] * 60)
            text = r.stdout.decode(errors="replace")
            print(f"exit {r.returncode}, {len(text):>6} characters, {time.monotonic() - start:4.0f} s: {' '.join(command)}", flush=True)
            if r.returncode:
                sys.exit(f"The command failed. The end of its output:\n{text[-3000:]}")
            if len(text) > KEPT:
                sys.exit(f"The lab desktop would keep only the last {KEPT} characters of this output.")
    print("Every command works. No result was recorded.")


if __name__ == "__main__":
    if len(sys.argv) != 2:
        sys.exit(__doc__)
    main(Path(sys.argv[1]).resolve())
