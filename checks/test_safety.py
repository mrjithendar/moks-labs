"""python3 checks/test_safety.py: each line of BAD must be caught, each line of GOOD must pass."""
import json
import shutil
import sys
import tempfile
from pathlib import Path

import new_tests
import safety
import steps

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

# Only the shared files may download, word for word.
one, other = safety.SHARED["programs.py"].read_text(), safety.SHARED["nodes.py"].read_text()
wrong += [f"{name}: expected {'let through' if good else 'checked'}" for name, text, good in [
    ("t/programs.py", one, True), ("t/programs.py", one + "\n", False), ("t/other.py", one, False), ("t/nodes.py", other, True), ("t/nodes.py", one, False)]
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
for name, good in [("articles/a-test/test.py", True), ("emulated/a-test/steps.json", True), ("emulated/other/steps.json", False), ("articles/a-test-2/test.py", False), ("checks/safety.py", False), (".github/workflows/check.yml", False)]:
    if (not new_tests.outside([name], "test/a-test")) != good:
        wrong.append(f"a pull request for a-test that changes {name}: expected {'fine' if good else 'a problem'}")

# A test for the emulated Kubernetes runs outside the closed box: steps and manifests, and no program of its own.
GOOD_STEPS = [
    ["kubectl", "get", "pods", "-A", "-o", "jsonpath={range .items[*]}{.metadata.name}{\"\\n\"}{end}"], ["kubectl", "apply", "-f", "a.yaml"], ["kubectl", "delete", "pod", "$pod", "--wait=false"],
    ["kubectl", "patch", "deployment", "web", "-p", '{"spec":{"replicas":3}}'], ["kubectl", "auth", "can-i", "get", "pods", "--as=user"], ["kubectl", "drain", "worker-1", "--ignore-daemonsets"],
    ["kubectl", "taint", "nodes", "worker-1", "only=this:NoSchedule-"], ["kubectl", "rollout", "status", "deployment/web", "--timeout=30s"],
]
BAD_STEPS = [
    ["bash", "x.sh"], ["kubectl", "exec", "web", "--", "sh"], ["kubectl", "proxy"], ["kubectl", "config", "view"], ["kubectl", "get", "--raw", "/api"], ["kubectl", "--server=x", "get", "pods"],
    ["kubectl", "get", "pods", "--kubeconfig=x"], ["kubectl", "get", "pods", "-s", "x"], ["kubectl", "get", "pods", "--token", "x"], ["kubectl", "apply", "-f", "/etc/passwd"], ["kubectl", "apply", "-f", "../a.yaml"],
    ["kubectl", "apply", "-f", "https://example.com/a.yaml"], ["kubectl", "apply", "--filename=b.yaml"], ["kubectl", "apply", "-f=b.yaml"], ["kubectl", "apply", "-fb.yaml"], ["kubectl", "apply", "-k", "x"], ["kubectl", "apply", "-f", "-"],
    ["kubectl", "create", "configmap", "x", "--from-file=/etc/passwd"], ["kubectl", "get", "pods", "-o", "go-template-file=/etc/passwd"], ["kubectl", "get", "pods", "--output=jsonpath-file=x"], ["kubectl", "get", "pods", "$gone"],
    ["kubectl", "patch", "crd", "x", "-p", '{"spec":{"con\\u0076ersion":1}}'], ["kubectl", "patch", "crd", "x", "-p", '{"spec":{"conversion":1}}'], ["kubectl", "get", "pods", "-w"], "kubectl get pods", ["kubectl"],
]
folder = Path(tempfile.mkdtemp()) / "a-test"
folder.mkdir()
for name in steps.SHARED:
    shutil.copy(Path(__file__).with_name(name), folder)
emulated = {**fine, "id": "a-test", "title": "One, on an emulated Kubernetes", "needs": ["kubectl", "openssl"], "run": [["python3", "steps.py"]]}


def judged(run=("kubectl", "get", "pods"), step=None, lab=None, **files):
    """What new_tests.py finds in a folder with these steps, this lab.json and these files."""
    plan = {"steps": [{"say": "one pod", "run": ["kubectl", "get", "pods", "-o", "name"], "keep": "pod"},
                      {"say": "it holds", "kind": "article", "run": run if isinstance(run, str) else list(run), "expect": {"exit": 0}, **(step or {})}]}
    texts = {"lab.json": json.dumps({**emulated, **(lab or {})}), "steps.json": json.dumps(plan), "a.yaml": "kind: Namespace\n", **{k.replace("_", "."): v for k, v in files.items()}}
    before = {name: (folder / name).read_text() for name in texts if (folder / name).exists()}
    for name, text in texts.items():
        (folder / name).write_text(text)
    found = list(new_tests.shape(folder, emulated=True))
    for name in texts:
        (folder / name).unlink()
    for name, text in before.items():
        (folder / name).write_text(text)
    return found


wrong += [f"a good step is refused: {run}: {found}" for run in GOOD_STEPS if (found := judged(run))]
wrong += [f"a bad step passes: {run}" for run in BAD_STEPS if not judged(run)]
HOOK = "kind: Validating" + "WebhookConfiguration"
for case in [{"lab": {"title": "One"}}, {"lab": {"run": [["python3", "test.py"]]}}, {"lab": {"needs": ["kubectl"]}}, {"test_py": "x"}, {"steps_py": "print(1)"}, {"nodes_py": "x"}, {"b_json": "{}"}, {"a_yaml": HOOK},
             {"a_yaml": 'kind: "Validating\\x57ebhookConfiguration"'}, {"steps_json": "[]"}, {"steps_json": "x"}, {"step": {"kind": "sure"}}, {"step": {"kind": None}}, {"step": {"within": 900}}, {"step": {"expect": {}}},
             {"step": {"expect": {"matches": "x"}}}, {"step": {"expect": {"same_as": "gone"}}}, {"step": {"expect": {"contains": ["$gone"]}}}, {"step": {"stop": "kube-scheduler"}}, {"step": {"shell": "ls"}}]:
    if not judged(**case):
        wrong.append(f"an emulated test with {case} passes")
print("\n".join(wrong) or f"{len(BAD) + len(BAD_IN_TEST)} bad lines caught, {len(GOOD)} good lines passed, 9 lab.json files and {len(GOOD_STEPS) + len(BAD_STEPS)} steps judged")
sys.exit(bool(wrong))
