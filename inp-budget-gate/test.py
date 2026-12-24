"""When does the article's check-inp.mjs fail a build? It runs the file beside this one, unchanged from the article.

"article": the article states it. "open": the article doesn't say, and this run answers it.
No browser: no INP is measured here.
"""
import os
import shutil
import subprocess
import sys
import tempfile
from pathlib import Path

HERE = Path(__file__).resolve().parent
failed = 0


def check(kind, words, ok, seen=""):
    global failed
    failed += not ok
    print(f"{'ok    ' if ok else 'NOT OK'}  {kind:<8} {words}" + ("" if ok else f"\n        seen: {str(seen)[-600:]!r}"))


def gate(recorded, budget=None, command=("node", "check-inp.mjs")):
    """Runs the gate in an empty folder with this inp.json (None: no such file). Returns the exit code and the output."""
    folder = Path(tempfile.mkdtemp())
    shutil.copy(HERE / "check-inp.mjs", folder)
    if recorded is not None:
        (folder / "inp.json").write_text(recorded)
    env = {k: v for k, v in os.environ.items() if k != "INP_BUDGET_MS"}
    if budget is not None:
        env["INP_BUDGET_MS"] = budget
    r = subprocess.run(command, cwd=folder, env=env, capture_output=True, text=True, timeout=60)
    return r.returncode, r.stdout + r.stderr


print("Node.js " + subprocess.run(["node", "--version"], capture_output=True, text=True).stdout.strip())

print("\nWith a value")
got = [gate(f'{{"inp": {ms}}}') for ms in (120, 200, 208)]
check("article", "120 ms and 200 ms pass the default budget of 200 ms, 208 ms fails with 1", [c for c, _ in got] == [0, 0, 1], got)
check("article", "it prints one line with the value and the budget", got[2][1] == "INP 208 ms, budget 200 ms\n", got[2])
check("article", "INP_BUDGET_MS changes the budget", (gate('{"inp": 208}', "300")[0], gate('{"inp": 120}', "100")[0]) == (0, 1))

print("\nWithout a value")
got = [gate(text) for text in ("{}", '{"inp": null}', '{"inp": "120"}')]
check("article", "a file without a number fails with 2", [c for c, _ in got] == [2, 2, 2], got)
code, out = gate(None)
check("open", "without any inp.json, as after a Playwright run that recorded nothing, it fails with 1 and a Node.js error, not with 2", code == 1 and "ENOENT" in out, (code, out))

print("\nSettings and command lines that mislead")
code, out = gate('{"inp": 900}', "200ms")
check("open", 'a budget with a unit, INP_BUDGET_MS="200ms", is not a number: 900 ms passes with 0', (code, out) == (0, "INP 900 ms, budget NaN ms\n"), (code, out))
code, out = gate('{"inp": 16}', "")
check("open", 'an empty INP_BUDGET_MS counts as a budget of 0: 16 ms fails with 1', (code, out) == (1, "INP 16 ms, budget 0 ms\n"), (code, out))
line = 'node check-inp.mjs; echo "exit code $?"'
plain, strict = gate('{"inp": 900}', command=("bash", "-c", line)), gate('{"inp": 900}', command=("bash", "-e", "-c", line))
check("open", "the article's command line hides the failure in a plain shell: it prints exit code 1 and ends with 0", plain[0] == 0 and "exit code 1" in plain[1], plain)
check("open", "in a shell with -e, as in a GitHub Actions run step, the same line fails with 1", strict[0] == 1, strict)

print(f"\n{failed} of the checks differ" if failed else "\nEvery check matches")
print("Not tested: the Playwright script, Lighthouse, a browser, and so no INP value of any page.")
sys.exit(bool(failed))
