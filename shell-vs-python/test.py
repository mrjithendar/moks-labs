"""Runs every example in examples.md and compares output, error text and exit status with the comments under it.

# Run: a command, # Exit status: a number (0 without it), # Output: standard output, # Stderr: standard error (empty
without it). `sh` is dash, and LC_ALL=C sorts in byte order, as in the article. mock_api.py listens on 127.0.0.1 only.
"""
import os
import re
import shutil
import socket
import subprocess
import sys
import tempfile
import time
from pathlib import Path

NAME = re.compile(r"^# ([\w.-]+\.(?:sh|py))$", re.M)


def examples():
    """The files of each group: [[(name, code), ...], ...]."""
    text = Path(__file__).with_name("examples.md").read_text()
    for group in text.split("\n## Group ")[1:]:
        blocks = re.findall(r"^```\w+\n(.*?)^```$", group, re.S | re.M)
        yield [(NAME.search(code).group(1), code) for code in blocks]


def cases(code):
    for part in re.split(r"^# Run: ", code, flags=re.M)[1:]:
        command, *lines = part.rstrip("\n").split("\n")
        case, section = {"command": command, "status": 0, "Output": "", "Stderr": ""}, None
        for line in lines:
            if line.startswith("# Exit status: "):
                case["status"] = int(line.split(": ")[1])
            elif line in ("# Output:", "# Stderr:"):
                section = line[2:-1]
            else:
                case[section] += line[2:] + "\n"
        yield case


groups = list(examples())
files = {name: code for group in groups for name, code in group}
root = Path(tempfile.mkdtemp())
(root / "bin").mkdir()
for name, target in (("bash", "bash"), ("sh", "dash"), ("python3", "python3")):
    (root / "bin" / name).symlink_to(shutil.which(target))
env = {"PATH": f"{root / 'bin'}:/usr/local/bin:/usr/bin:/bin", "LC_ALL": "C", "LANG": "C", "TERM": "dumb", "PYTHONDONTWRITEBYTECODE": "1"}

practice = root / "practice"
practice.mkdir()
subprocess.run(["bash", "-c", files["setup.sh"]], cwd=practice, env=env, check=True)
(root / "mock_api.py").write_text(files["mock_api.py"])
server = subprocess.Popen(["python3", "mock_api.py"], cwd=root, env=env)
for _ in range(100):
    with socket.socket() as s:
        if s.connect_ex(("127.0.0.1", 8765)) == 0:
            break
    time.sleep(0.1)

for command in (["bash", "--version"], ["python3", "--version"], ["jq", "--version"], ["curl", "--version"]):
    print(subprocess.run(command, env=env, capture_output=True, text=True).stdout.splitlines()[0])
print()

total = failed = 0
try:
    for number, group in enumerate(groups):
        folder = root / f"group-{number}"
        shutil.copytree(practice, folder)
        for name, code in group:
            (folder / name).write_text(code)
        for name, code in group:
            seen = []
            for case in cases(code):
                total += 1
                r = subprocess.run(["bash", "-c", case["command"]], cwd=folder, env={**env, "HOME": str(folder)}, capture_output=True, text=True, timeout=60)
                got = {"status": r.returncode, "Output": r.stdout, "Stderr": r.stderr}
                wrong = [f"{k}: {got[k]!r}, the article says {case[k]!r}" for k in got if got[k] != case[k]]
                failed += bool(wrong)
                seen.append((case["command"], wrong))
            if seen:
                print(f"{'NOT OK' if any(w for _, w in seen) else 'ok    '}  {name} ({len(seen)} run{'s' * (len(seen) > 1)})")
            for command, wrong in seen:
                if wrong:
                    print(f"        {command}\n          " + "\n          ".join(wrong))
finally:
    server.terminate()
    server.wait()

print(f"\n{total} runs, {failed} differ from the article")
print("Not tested: the excerpts from other repositories and the ShellCheck notes.")
sys.exit(bool(failed))
