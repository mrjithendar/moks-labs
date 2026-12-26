import os, sys, json, subprocess, tempfile, pathlib, dataclasses, types

fails = 0


def check(ok, stmt, seen=""):
    global fails
    if not ok:
        fails += 1
    print(("ok" if ok else "NOT OK"), "-", stmt, "" if ok else f"(seen: {seen})")


def run(cmd, **kw):
    return subprocess.run(cmd, capture_output=True, text=True, timeout=120, **kw)


TMP = pathlib.Path(tempfile.mkdtemp(dir=os.environ.get("TMPDIR") or None))
env = dict(os.environ)
env.update({"HELM_CACHE_HOME": str(TMP / "hc"), "HELM_CONFIG_HOME": str(TMP / "hcf"),
            "HELM_DATA_HOME": str(TMP / "hd"), "CHECKPOINT_DISABLE": "1"})

print(sys.version.split()[0], "python")
print(run(["helm", "version", "--short"], env=env).stdout.strip())
print(run(["terraform", "version"], env=env).stdout.splitlines()[0])
print(run(["bash", "--version"]).stdout.splitlines()[0])

# ---------- Step 1: annotation property (copied from the article) ----------
@dataclasses.dataclass
class Entry:  # wrapper class so the article's property can run
    org: str
    folder: str
    path: pathlib.Path
    rel: str

    @property
    def annotation(self) -> str:
        """Where the sidecar writes the file, under its dashboards folder."""
        return f"{self.org}/{self.folder}" if self.folder else self.org


dp = TMP / "dash"
dp.mkdir()
landing = Entry("public", "", dp / "l.json", "public/l.json")
plat = Entry("public", "Platform", dp / "abc.json", "public/Platform/abc.json")
priv = Entry("private", "Jithendar.com", dp / "p.json", "private/Jithendar.com/p.json")
check(plat.annotation == "public/Platform", "annotation is org/folder for a folder entry", plat.annotation)
check(priv.annotation == "private/Jithendar.com", "annotation private/Jithendar.com", priv.annotation)
check(landing.annotation == "public", "annotation is just the org for the landing page", landing.annotation)
check(1 + 9 + 2 == 12 and 12 + 9 == 21, "directory table: 12 public + 9 private = 21 deployed")

# ---------- Step 2: ConfigMap per dashboard (copied dict, trimmed) ----------
def render(e, d):
    return {
        "apiVersion": "v1",
        "kind": "ConfigMap",
        "metadata": {
            "name": f"dashboard-{d['uid']}",
            "namespace": "grafana-dashboards",
            "labels": {"grafana_dashboard": "1",
                       "app.kubernetes.io/managed-by": "mrjithendar-monitoring",
                       "monitoring.jithendar.com/org": e.org},
            "annotations": {"grafana_folder": e.annotation,
                            "monitoring.jithendar.com/source": e.rel},
        },
        "data": {f"{d['uid']}.json": e.path.read_text(encoding="utf-8")},
    }


plat.path.write_text(json.dumps({"uid": "abc", "title": "T"}), encoding="utf-8")
d = json.loads(plat.path.read_text())
item = render(plat, d)
m = item["metadata"]
check(m["name"] == "dashboard-abc" and "abc.json" in item["data"], "ConfigMap named dashboard-<uid> with <uid>.json key", m["name"])
check(m["labels"]["grafana_dashboard"] == "1" and m["labels"]["app.kubernetes.io/managed-by"] == "mrjithendar-monitoring", "labels for sidecar and prune present")
check(m["annotations"]["grafana_folder"] == "public/Platform", "grafana_folder annotation is public/Platform", m["annotations"])

# size claim: 900 KiB dashboard fits with metadata under 1 MiB
big = TMP / "dash" / "big.json"
big.write_text(json.dumps({"uid": "big", "pad": "x" * (900 * 1024 - 30)}), encoding="utf-8")
be = Entry("public", "Platform", big, "public/Platform/big.json")
sz = len(json.dumps(render(be, {"uid": "big"})).encode())
check(big.stat().st_size >= 899 * 1024 and sz < 1024 * 1024, "a 900 KiB dashboard plus metadata stays under the 1 MiB ConfigMap limit", sz)

# ---------- Steps 3-5: values file, parsed by helm ----------
VALUES = """
sidecar:
  dashboards:
    enabled: true
    SCProvider: false
    label: grafana_dashboard
    labelValue: "1"
    searchNamespace: grafana-dashboards
    resource: configmap
    folder: /tmp/dashboards
    folderAnnotation: grafana_folder
    skipReload: true
dashboardProviders:
  dashboardproviders.yaml:
    apiVersion: 1
    providers:
      - name: public
        orgId: 1
        type: file
        disableDeletion: false
        editable: false
        allowUiUpdates: false
        updateIntervalSeconds: 30
        options:
          path: /tmp/dashboards/public
          foldersFromFilesStructure: true
      - name: private
        orgId: 1
        type: file
        disableDeletion: false
        editable: false
        allowUiUpdates: false
        updateIntervalSeconds: 30
        options:
          path: /tmp/dashboards/private
          foldersFromFilesStructure: true
rbac:
  create: false
"""


def mkchart(name, defaults):
    c = TMP / name
    (c / "templates").mkdir(parents=True)
    (c / "Chart.yaml").write_text("apiVersion: v2\nname: t\nversion: 0.1.0\n")
    (c / "values.yaml").write_text(defaults)
    (c / "templates" / "t.yaml").write_text("{{ .Values | toJson }}\n")
    return c


def helm_json(chart, *vals):
    cmd = ["helm", "template", "t", str(chart)]
    for v in vals:
        cmd += ["-f", str(v)]
    r = run(cmd, env=env)
    for line in r.stdout.splitlines():
        if line.startswith("{"):
            return json.loads(line)
    print("helm failed:", r.stderr[:300])
    return {}


c1 = mkchart("chart1", "{}\n")
(TMP / "values.yaml").write_text(VALUES)
grafana = helm_json(c1, TMP / "values.yaml")
sc = grafana.get("sidecar", {}).get("dashboards", {})
check(sc.get("SCProvider") is False, "SCProvider is false so the chart's own provider is off", sc.get("SCProvider"))
check(sc.get("label") == "grafana_dashboard" and sc.get("labelValue") == "1", "label grafana_dashboard pinned to value \"1\" (string)", (sc.get("label"), sc.get("labelValue")))
check(sc.get("searchNamespace") == "grafana-dashboards" and sc.get("resource") == "configmap", "sidecar watches only grafana-dashboards and only configmaps")
check(sc.get("skipReload") is True and sc.get("folderAnnotation") == "grafana_folder", "skipReload true, folderAnnotation grafana_folder")
check(grafana.get("rbac", {}).get("create") is False, "rbac.create is false")
provs = grafana.get("dashboardProviders", {}).get("dashboardproviders.yaml", {}).get("providers", [])
check([p["name"] for p in provs] == ["public", "private"], "two providers: public and private", [p.get("name") for p in provs])
check(all(p["orgId"] == 1 for p in provs), "both providers say orgId 1 in the values file")
check(len({p["options"]["path"] for p in provs}) == 2, "each provider has its own path")
check(all(p["updateIntervalSeconds"] == 30 and p["options"]["foldersFromFilesStructure"] is True and p["editable"] is False and p["allowUiUpdates"] is False and p["disableDeletion"] is False for p in provs), "providers poll every 30 s, folders from structure, read-only, deletion allowed")
check(os.path.join(sc.get("folder", ""), plat.annotation) == "/tmp/dashboards/public/Platform", "public/Platform lands in /tmp/dashboards/public/Platform", os.path.join(sc.get("folder", ""), plat.annotation))

# ---------- Step 7: contract test lines (copied) ----------
render_configmaps = types.SimpleNamespace(NAMESPACE="grafana-dashboards")  # stand-in for the module
sidecar = sc
scope = {"sidecar": sidecar, "item": item, "render_configmaps": render_configmaps, "grafana": grafana}
asserts = [
    "assert sidecar['label'] in item['metadata']['labels']",
    "assert sidecar['searchNamespace'] == render_configmaps.NAMESPACE",
    "assert sidecar['folderAnnotation'] in item['metadata']['annotations']",
    "paths = {p['options']['path'] for f in grafana['dashboardProviders'].values() for p in f['providers']}\nassert {f\"{sidecar['folder']}/public\", f\"{sidecar['folder']}/private\"} <= paths",
]
for a in asserts:
    try:
        exec(a, scope)
        check(True, "contract: " + a.splitlines()[-1][:80])
    except Exception as ex:
        check(False, "contract: " + a.splitlines()[-1][:80], repr(ex))

# ---------- Step 6: prune lines (copied) with a fake kubectl ----------
bin_ = TMP / "bin"
bin_.mkdir()
k = bin_ / "kubectl"
k.write_text('#!/bin/bash\necho "$@" > "$RUNNER_TEMP/args"\nprintf "configmap/dashboard-zeta\\nconfigmap/dashboard-alpha\\nconfigmap/dashboard-old\\n"\n')
k.chmod(0o755)
script = TMP / "prune.sh"
script.write_text('''kubectl -n "$NAMESPACE" get configmaps -l "$SELECTOR" -o name | sed 's|^configmap/||' | sort > "$RUNNER_TEMP/live"
comm -13 "$RUNNER_TEMP/wanted" "$RUNNER_TEMP/live" > "$RUNNER_TEMP/removed"
''')
rt = TMP / "rt"
rt.mkdir()
env2 = dict(env, PATH=f"{bin_}:{env['PATH']}", RUNNER_TEMP=str(rt), NAMESPACE="grafana-dashboards", SELECTOR="app.kubernetes.io/managed-by=mrjithendar-monitoring")
(rt / "wanted").write_text("dashboard-alpha\ndashboard-zeta\n")
r = run(["bash", str(script)], env=env2)
removed = (rt / "removed").read_text()
check(removed == "dashboard-old\n", "prune removes only the live ConfigMap that is no longer wanted", (removed, r.stderr[:200]))
(rt / "wanted").write_text("")
run(["bash", str(script)], env=env2)
removed = (rt / "removed").read_text().split()
check(removed == ["dashboard-alpha", "dashboard-old", "dashboard-zeta"], "an empty wanted list would delete every dashboard", removed)

# ---------- Step 4: Terraform merge ----------
tf = TMP / "tf"
tf.mkdir()
(tf / "main.tf").write_text('''
locals {
  grafana_public_org_id = 2
  grafana_providers = [
    { name = "public", orgId = 1, type = "file", options = { path = "/tmp/dashboards/public" } },
    { name = "private", orgId = 1, type = "file", options = { path = "/tmp/dashboards/private" } },
  ]
  dp = { "dashboardproviders.yaml" = {
  apiVersion = 1
  providers  = [for p in local.grafana_providers :
    merge(p, { orgId = p.name == "public" ? local.grafana_public_org_id : p.orgId })]
} }
}
output "dp" { value = local.dp }
''')
i = run(["terraform", "init", "-input=false", "-no-color"], cwd=tf, env=env)
a = run(["terraform", "apply", "-auto-approve", "-input=false", "-no-color"], cwd=tf, env=env)
o = run(["terraform", "output", "-json", "dp"], cwd=tf, env=env)
try:
    out = json.loads(o.stdout)["dashboardproviders.yaml"]["providers"]
    ids = {p["name"]: p["orgId"] for p in out}
    check(ids == {"public": 2, "private": 1}, "Terraform merge moves only the public provider to the public org id", ids)
    check(out[0]["options"]["path"] == "/tmp/dashboards/public", "merge keeps the other provider fields")
except Exception as ex:
    check(False, "Terraform merge moves only the public provider to the public org id", (repr(ex), i.stderr[:200], a.stderr[:200]))

# ---------- Helm replaces lists whole ----------
c2 = mkchart("chart2", "providers:\n  - {name: public, orgId: 1, type: file}\n  - {name: private, orgId: 1, type: file}\nother: {a: 1, b: 2}\n")
(TMP / "over.yaml").write_text("providers:\n  - {name: public, orgId: 2}\nother: {b: 3}\n")
res = helm_json(c2, TMP / "over.yaml")
check(res.get("providers") == [{"name": "public", "orgId": 2}], "Helm replaces a list whole when merging values (no per-item patch)", res.get("providers"))
check(res.get("other") == {"a": 1, "b": 3}, "control: Helm merges maps key by key", res.get("other"))

print("failures:", fails)
sys.exit(1 if fails else 0)
