"""python3 checks/test_trial.py: the trial of a test for a new article runs every tool of checks/tools.json, and gets no network."""
import json
import subprocess
import sys
import tempfile
from pathlib import Path

HERE = Path(__file__).resolve().parent
TRY = """import subprocess, socket, urllib.request, pathlib, sys
lines = {
    "node": "node -e console.log(process.version)", "go": "go run main.go", "helm": "helm template chart", "kubectl": "kubectl kustomize .",
    "terraform": "terraform init -input=false", "tofu": "tofu init -input=false", "promtool": "promtool check rules rules.yml",
    "actionlint": "actionlint ci.yml", "hadolint": "hadolint Dockerfile",
}
for tool in sys.argv[1:]:
    r = subprocess.run(lines[tool].split(), capture_output=True, text=True)
    print(tool, r.returncode, (r.stderr if r.returncode else "").strip()[-300:])
    assert r.returncode == 0, tool
for reach in (lambda: urllib.request.urlopen("https://example.com", timeout=5), lambda: socket.create_server(("127.0.0.1", 0)), lambda: pathlib.Path("/tmp/x").write_text("x")):
    try:
        reach()
    except OSError:
        continue
    sys.exit("the test got out of the box")
print("nothing outside the box answered")
"""
FILES = {
    "test.py": TRY, "main.go": "package main\n\nfunc main() { println(1) }\n", "main.tf": 'resource "terraform_data" "one" {}\n',
    "chart/Chart.yaml": "apiVersion: v2\nname: chart\nversion: 1.0.0\n", "chart/templates/a.yaml": "apiVersion: v1\nkind: ConfigMap\nmetadata: {name: a}\n",
    "kustomization.yaml": "resources: [a.yaml]\n", "a.yaml": "apiVersion: v1\nkind: ConfigMap\nmetadata: {name: a}\n",
    "rules.yml": "groups:\n  - name: a\n    rules:\n      - {alert: Down, expr: up == 0}\n",
    "ci.yml": "on: push\njobs:\n  a:\n    runs-on: ubuntu-24.04\n    steps:\n      - run: echo hi\n",
    "Dockerfile": "FROM debian:13\nCOPY a /a\n",
}


def trial(folder, files, run, needs):
    for name, text in files.items():
        (folder / name).parent.mkdir(parents=True, exist_ok=True)
        (folder / name).write_text(text)
    (folder / "lab.json").write_text(json.dumps({"needs": needs, "timeout_minutes": 5, "run": run}))
    return subprocess.run(["bash", str(HERE / "trial.sh"), str(folder)], stdout=subprocess.PIPE, stderr=subprocess.STDOUT, text=True)


tools = list(json.loads((HERE / "tools.json").read_text()))
with tempfile.TemporaryDirectory() as tmp:
    good = trial(Path(tmp) / "good", FILES, [["python3", "test.py", *tools]], tools)
    print(good.stdout)
    bad = trial(Path(tmp) / "bad", {"test.py": "import sys; print('NOT OK'); sys.exit(1)\n"}, [["python3", "test.py"]], ["python3"])
    ok = good.returncode == 0 and "Every command works" in good.stdout and bad.returncode != 0 and "NOT OK" in bad.stdout
sys.exit(None if ok else f"the trial doesn't work\n{bad.stdout}")
