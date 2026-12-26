"""python3 checks/test_safety.py: each line of BAD must be caught, each line of GOOD must pass."""
import json
import shutil
import sys
import tempfile
from pathlib import Path

import new_tests
import safety

BAD = [
    "-----BEGIN OPENSSH " + "PRIVATE KEY-----", "key = AK" + "IA" + "ABCDEFGHIJKLMNOP", "gh" + "p_" + "a1" * 18, "sk" + "-" + "ab12" * 8,
    "psql postgres://" + "app:hunter2@db/shop", "mail someone@" + "gmail.com", "ssh 8.8." + "4.4", "ping db.corp." + "internal",
]
BAD_IN_TEST = [
    "sudo ls", 'run(["sudo", "ls"])', "mount /dev/sda1 /mnt", "pip install requests", '["npm", "install"]', "npx thing", "git clone x",
    "curl https://get.somewhere.io/install.sh", "# Run: sudo reboot",
]
GOOD = [
    "curl http://127.0.0.1:8765/v1/status", "Authorization: Bearer example-token", "user@example.com", "https://api.example.com/v1",
    "# mounting needs sudo, so this is not tested", "listens on 10.42.0.7 and 192.0.2.1", "version 1.2.3.4.5", "the amount is 3",
    "postgres://app:${PASSWORD}@localhost/shop", 'print("goes on")',
]
wrong = [f"missed: {b}" for b in BAD if not list(safety.problems(Path("x.md"), b, False))]
wrong += [f"missed in a test: {b}" for b in BAD_IN_TEST if not list(safety.problems(Path("t/x.sh"), b, True))]
wrong += [f"wrongly caught: {g}: {p}" for g in GOOD for p in safety.problems(Path("t/x.sh"), g, True)]

# The one file that may download is the shared one, word for word.
one = safety.SHARED.read_text()
wrong += [f"{name}: expected {'let through' if good else 'checked'}" for name, text, good in [("t/programs.py", one, True), ("t/programs.py", one + "\n", False), ("t/other.py", one, False)]
          if safety.shared(Path(name), text) != good]
if not list(safety.problems(Path("t/programs.py"), one, True)):
    wrong.append("a changed programs.py would not be caught")

folder = Path(tempfile.mkdtemp())
(folder / "test.py").write_text("")
fine = {"id": "one", "title": "One", "articles": ["one"], "needs": ["python3"], "minutes": 1, "timeout_minutes": 5, "min_free_gb": 1,
        "run": [["python3", "test.py"]]}
for change, good in [({}, True), ({"id": "One!"}, False), ({"minutes": 9}, False), ({"run": []}, False), ({"extra": 1}, False),
                     ({"run": [["bash", "-c", "ls"]]}, False), ({"run": [["python3", "../test.py"]]}, False), ({"run": [["python3", "no.py"]]}, False),
                     ({"articles": ["https://x"]}, False)]:
    (folder / "lab.json").write_text(json.dumps({**fine, **change}))
    if (not list(safety.lab(folder / "lab.json", set()))) != good:
        wrong.append(f"lab.json with {change}: expected {'fine' if good else 'a problem'}")
# The shape of a test for a new article, and what its pull request may change.
new = folder / "a-test"
for change, extra, good in [({}, {}, True), ({"id": "other"}, {}, False), ({"timeout_minutes": 30}, {}, False), ({"needs": ["docker"]}, {}, False),
                            ({"articles": ["a", "b"]}, {}, False), ({}, {"tool.bin": ""}, False), ({}, {"big.txt": "x" * 70_000}, False)]:
    shutil.rmtree(new, ignore_errors=True)
    new.mkdir()
    for name, text in {"lab.json": json.dumps({**fine, "id": "a-test", **change}), "test.py": "", "README.md": "", **extra}.items():
        (new / name).write_text(text)
    if (not list(new_tests.shape(new))) != good:
        wrong.append(f"a test with {change or list(extra)}: expected {'fine' if good else 'a problem'}")
for name, good in [("articles/a-test/test.py", True), ("articles/a-test-2/test.py", False), ("checks/safety.py", False), (".github/workflows/check.yml", False)]:
    if (not new_tests.outside([name], "test/a-test")) != good:
        wrong.append(f"a pull request for a-test that changes {name}: expected {'fine' if good else 'a problem'}")
print("\n".join(wrong) or f"{len(BAD) + len(BAD_IN_TEST)} bad lines caught, {len(GOOD)} good lines passed, 9 lab.json files judged")
sys.exit(bool(wrong))
