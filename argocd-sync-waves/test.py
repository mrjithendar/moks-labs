"""Argo CD 3.6.7's sync waves and hooks: the order of the article's example, and what is live after each step that fails.

Argo CD's own controller and repository server sync the article's manifests from a Git repository to an
emulated Kubernetes (nodes.py). Nothing runs inside a pod, so this test decides which Job fails and which Deployment never
gets ready, and shows what Argo CD makes of it. "article": the article states it. "open": the article leaves it open.
"""
import json
import re
from concurrent.futures import ThreadPoolExecutor

from cluster import check, finish, show, until
from nodes import OUTCOME, ArgoCD

WAVE, HOOK, POLICY = "argocd.argoproj.io/sync-wave", "argocd.argoproj.io/hook", "argocd.argoproj.io/hook-delete-policy"
FAILS, NEVER = {OUTCOME: "fails"}, {OUTCOME: "never-ready"}

# The article's files, word for word but for the smoke test's address: a test names no address outside itself, and no pod runs.
ARTICLE = {
    "10-preflight.yaml": """# PreSync: runs before anything else in this folder is applied
apiVersion: batch/v1
kind: Job
metadata:
  name: preflight
  annotations:
    argocd.argoproj.io/hook: PreSync
    argocd.argoproj.io/hook-delete-policy: BeforeHookCreation
spec:
  backoffLimit: 0
  activeDeadlineSeconds: 60          # a hook without a limit can block the sync for good
  template:
    spec:
      restartPolicy: Never
      containers:
        - name: check
          image: busybox:1.37
          command: ["sh", "-c", 'test -n "$POSTGRES_PASSWORD" && echo "password is set"']
          envFrom:
            - secretRef: {name: shop-db}   # created outside this Application
""",
    "20-config.yaml": """apiVersion: v1
kind: ConfigMap
metadata:
  name: shop-config
  annotations:
    argocd.argoproj.io/sync-wave: "-1"
data:
  PGHOST: db
  PGUSER: postgres
  PGDATABASE: postgres
""",
    "30-db.yaml": """apiVersion: v1
kind: Service
metadata:
  name: db                           # no annotation means wave 0
spec:
  selector: {app: db}
  ports: [{port: 5432}]
---
apiVersion: apps/v1
kind: Deployment
metadata:
  name: db
spec:
  progressDeadlineSeconds: 120       # how long Argo CD waits before it calls this wave failed
  strategy: {type: Recreate}
  selector:
    matchLabels: {app: db}
  template:
    metadata:
      labels: {app: db}
    spec:
      containers:
        - name: postgres
          image: postgres:18-alpine
          ports: [{containerPort: 5432}]
          envFrom:
            - secretRef: {name: shop-db}
          readinessProbe:            # this is what makes wave 1 wait for a usable database
            exec: {command: ["pg_isready", "-h", "127.0.0.1", "-U", "postgres"]}
            periodSeconds: 2
          volumeMounts:
            - {name: data, mountPath: /var/lib/postgresql}
      volumes:
        - name: data
          emptyDir: {}               # for the demo only: use a PersistentVolumeClaim
""",
    "40-migrate.yaml": """# Sync hook in wave 1: after the database is ready, before the web app changes
apiVersion: batch/v1
kind: Job
metadata:
  name: migrate
  annotations:
    argocd.argoproj.io/hook: Sync
    argocd.argoproj.io/hook-delete-policy: BeforeHookCreation
    argocd.argoproj.io/sync-wave: "1"
spec:
  backoffLimit: 1
  activeDeadlineSeconds: 120
  template:
    spec:
      restartPolicy: Never
      containers:
        - name: migrate
          image: postgres:18-alpine
          command: ["sh", "-c"]
          args:
            - PGPASSWORD="$POSTGRES_PASSWORD" psql -v ON_ERROR_STOP=1 -c "CREATE TABLE IF NOT EXISTS orders (id bigint PRIMARY KEY)"
          envFrom:
            - configMapRef: {name: shop-config}
            - secretRef: {name: shop-db}
""",
    "50-web.yaml": """apiVersion: v1
kind: Service
metadata:
  name: web
  annotations:
    argocd.argoproj.io/sync-wave: "2"
spec:
  selector: {app: web}
  ports: [{port: 80, targetPort: 8080}]
---
apiVersion: apps/v1
kind: Deployment
metadata:
  name: web
  annotations:
    argocd.argoproj.io/sync-wave: "2"
spec:
  progressDeadlineSeconds: 120
  selector:
    matchLabels: {app: web}
  template:
    metadata:
      labels: {app: web}
    spec:
      containers:
        - name: web
          image: nginxinc/nginx-unprivileged:1.29-alpine
          ports: [{containerPort: 8080}]
          readinessProbe:
            httpGet: {path: /, port: 8080}
            periodSeconds: 2
""",
    "60-smoke-test.yaml": """# PostSync: runs only after every resource above is healthy
apiVersion: batch/v1
kind: Job
metadata:
  name: smoke-test
  annotations:
    argocd.argoproj.io/hook: PostSync
    argocd.argoproj.io/hook-delete-policy: BeforeHookCreation
spec:
  backoffLimit: 0
  activeDeadlineSeconds: 60
  template:
    spec:
      restartPolicy: Never
      containers:
        - name: smoke-test
          image: busybox:1.37
          command: ["wget", "-q", "-O", "/dev/null", "-T", "5", "http://localhost/"]
""",
    "70-on-failure.yaml": """# SyncFail: runs only when a sync has failed. Send your alert or clean up here.
apiVersion: batch/v1
kind: Job
metadata:
  name: on-failure
  annotations:
    argocd.argoproj.io/hook: SyncFail
    argocd.argoproj.io/hook-delete-policy: BeforeHookCreation
spec:
  backoffLimit: 0
  activeDeadlineSeconds: 60
  template:
    spec:
      restartPolicy: Never
      containers:
        - name: notify
          image: busybox:1.37
          command: ["echo", "the shop sync failed"]
""",
}


# ---- a small app with the same stages, for the failures ---------------------------------------------------------------
def pods(does, image="app:v1"):
    return {"metadata": {"annotations": does}, "spec": {"restartPolicy": "Never", "containers": [{"name": "main", "image": image}]}}


def job(name, hook=None, wave=None, does=None, image="app:v1", generate=False, **notes):
    marks = {**({HOOK: hook} if hook else {}), **({WAVE: wave} if wave else {}), **notes}
    return {"apiVersion": "batch/v1", "kind": "Job", "metadata": {("generateName" if generate else "name"): name, "annotations": marks},
            "spec": {"backoffLimit": 0, "template": pods(does or {}, image)}}


def deployment(name, wave, version, does=None):
    template = pods(does or {}, f"{name}:{version}")
    template["metadata"]["labels"] = {"app": name}
    del template["spec"]["restartPolicy"]
    return {"apiVersion": "apps/v1", "kind": "Deployment", "metadata": {"name": name, "annotations": {WAVE: wave}},
            "spec": {"progressDeadlineSeconds": 5, "selector": {"matchLabels": {"app": name}}, "template": template}}


def config(version, name="config", wave="-1"):
    return {"apiVersion": "v1", "kind": "ConfigMap", "metadata": {"name": name, "annotations": {WAVE: wave}}, "data": {"version": version}}


def app(version, bad=None, smoke=True, extra=()):
    """Six stages: PreSync, wave -1, 0, 1, 2 and PostSync, and a SyncFail hook. `bad` names the step that goes wrong."""
    def does(step, how):
        return how if step == bad else None
    def hook(name, *when):  # a name of its own in each version, so that the last version's Job is never taken for this one
        return job(f"{name}-{version}", *when, does=does(name, FAILS))
    return [hook("preflight", "PreSync"), config(version), deployment("api", "0", version, does("api", NEVER)),
            hook("migrate", "Sync", "1"), deployment("web", "2", version, does("web", NEVER)),
            *([hook("smoke-test", "PostSync")] if smoke else []), job("on-failure", "SyncFail"), *extra]


def files(folder, objects):
    return {f"{folder}/all.yaml": "\n---\n".join(json.dumps(o) for o in objects)}


def main(cluster):
    def live(ns):
        """Version by name: what the cluster holds after a sync, and which version's pods are ready."""
        images = {d["metadata"]["name"]: d["spec"]["template"]["spec"]["containers"][0]["image"].split(":")[1] for d in cluster.json("-n", ns, "deployments")["items"]}
        ready = {(p["metadata"]["labels"]["app"], p["spec"]["containers"][0]["image"].split(":")[1]) for p in cluster.json("-n", ns, "pods", "-l", "app")["items"]
                 if any(c["type"] == "Ready" and c["status"] == "True" for c in p["status"].get("conditions", []))}
        return {"config": cluster.json("-n", ns, "configmap", "config")["data"]["version"], **images, "serving": sorted(ready)}

    def jobs(ns):
        return {j["metadata"]["name"]: j for j in cluster.json("-n", ns, "jobs")["items"]}

    def phase(status):
        return status["operationState"]["phase"]

    def state(name):
        """What the app's page shows. Argo CD works it out again a moment after a sync."""
        status = cluster.look(name)["status"]
        return status["sync"]["status"], status["health"]["status"]

    def results(status):
        return {(r["kind"], r["name"]): r for r in status["operationState"].get("syncResult", {}).get("resources", [])}

    def table(status):
        return [f"{r['kind']:<11} {r['name']:<12} {r.get('hookPhase') if r.get('hookType') else r.get('status', ''):<10} {r.get('hookType', ''):<9} {r.get('message', '')[:70]}"
                for r in status["operationState"]["syncResult"]["resources"]]

    # ---- the article's example -----------------------------------------------------------------------------------------
    print("\nThe article's example, synced twice")
    cluster.kubectl("create", "namespace", "shop")
    cluster.kubectl("-n", "shop", "create", "secret", "generic", "shop-db", "--from-literal=POSTGRES_PASSWORD=example")
    commit = cluster.commit({f"shop/{name}": text for name, text in ARTICLE.items()})
    cluster.app("shop", "shop", "shop")
    status = cluster.sync("shop", commit)
    show(f"The sync of the seven files: {phase(status)}", *table(status))
    check("article", "every manifest is applied and the sync succeeds, without the SyncFail hook", phase(status) == "Succeeded" and "on-failure" not in jobs("shop"), status["operationState"])
    names = [(r["kind"], r["name"]) for r in status["operationState"]["syncResult"]["resources"]]
    wanted = [("Job", "preflight"), ("ConfigMap", "shop-config"), ("Service", "db"), ("Deployment", "db"), ("Job", "migrate"), ("Service", "web"), ("Deployment", "web"), ("Job", "smoke-test")]
    check("article", "the order is PreSync, wave -1, wave 0, the migration in wave 1, wave 2, PostSync", names == wanted, names)
    made = {(o["kind"], o["metadata"]["name"]): o["metadata"]["creationTimestamp"] for o in cluster.json("-n", "shop", "jobs,configmaps,deployments")["items"]}
    order = [made[k] for k in wanted if k in made]
    check("article", "each step is created after the one before it", order == sorted(order) and len(set(order)) == len(order), order)
    first = {n: j["metadata"]["uid"] for n, j in jobs("shop").items()}
    again = cluster.sync("shop", commit)
    second = {n: j["metadata"]["uid"] for n, j in jobs("shop").items()}
    check("article", "a second sync of the same commit runs all three hooks again", phase(again) == "Succeeded" and set(first) == set(second) == {"preflight", "migrate", "smoke-test"} and not set(first.values()) & set(second.values()), (first, second))
    unchanged = [r["message"] for k, r in results(again).items() if k[0] != "Job"]
    check("article", "and changes nothing else", all(m.endswith("unchanged") for m in unchanged), unchanged)

    # ---- one bad step at a time ----------------------------------------------------------------------------------------
    print("\nVersion 1, then version 2 with one bad step")
    unknown = {"apiVersion": "example.com/v1", "kind": "Unknown", "metadata": {"name": "x"}}
    late = {**deployment("late", "2", "v2")}
    late["spec"] = {**late["spec"], "replicas": "two"}
    cases = {"presync": {"bad": "preflight"}, "early-wave": {"bad": "api"}, "sync-hook": {"bad": "migrate"}, "postsync": {"bad": "smoke-test"},
             "last-wave": {"bad": "web", "smoke": False}, "unknown-kind": {"extra": (unknown,)}, "bad-value": {"extra": (late,)}, "last-with-postsync": {"bad": "web"}}
    with ThreadPoolExecutor(8) as pool:
        def everywhere(commit):
            return dict(zip(cases, pool.map(lambda c: cluster.sync(c, commit), cases)))
        for c in cases:
            cluster.kubectl("create", "namespace", c)
        commit = cluster.commit({k: v for c, how in cases.items() for k, v in files(c, app("v1", smoke=how.get("smoke", True))).items()}, "version 1")
        for c in cases:
            cluster.app(c, c, c)
        ones = everywhere(commit)
        check("open", "version 1 is live in every copy of the app", all(phase(s) == "Succeeded" for s in ones.values()), {c: s["operationState"]["message"] for c, s in ones.items()})
        commit = cluster.commit({k: v for c, how in cases.items() for k, v in files(c, app("v2", **how)).items()}, "version 2")
        twos = everywhere(commit)
    old, new = [("api", "v1"), ("web", "v1")], [("api", "v2"), ("web", "v2")]
    seen = {c: (phase(twos[c]), "on-failure" in jobs(c), live(c)) for c in cases}
    show("After version 2", *[f"{c:<19} {p:<10} SyncFail hook {'ran' if f else 'did not run':<12} config {v['config']}, api {v['api']}, web {v['web']}, ready: {', '.join(' '.join(s) for s in v['serving'])}" for c, (p, f, v) in seen.items()])

    def case(kind, name, words, result, fail_hook, holds):
        got = seen[name]
        check(kind, words, got[0] == result and got[1] == fail_hook and holds(got[2]), (got, twos[name]["operationState"].get("message")))
    case("article", "presync", "a PreSync hook fails: Failed, the SyncFail hook runs, version 1 is untouched", "Failed", True, lambda v: v == {"config": "v1", "api": "v1", "web": "v1", "serving": old})
    case("article", "early-wave", "a Deployment in an early wave never gets ready: Failed at its deadline, new config, old web app", "Failed", True, lambda v: (v["config"], v["web"]) == ("v2", "v1") and ("web", "v1") in v["serving"])
    case("article", "sync-hook", "a Sync hook between two waves fails: Failed, new config, old web app", "Failed", True, lambda v: (v["config"], v["api"], v["web"]) == ("v2", "v2", "v1"))
    case("article", "postsync", "a PostSync hook fails: Failed, and version 2 is live, not rolled back", "Failed", True, lambda v: v == {"config": "v2", "api": "v2", "web": "v2", "serving": new})
    case("article", "last-wave", "the last wave never gets ready and nothing comes after it: Succeeded, the SyncFail hook does not run, old web pods stay", "Succeeded", False, lambda v: v["config"] == "v2" and ("web", "v1") in v["serving"] and ("web", "v2") not in v["serving"])
    case("article", "last-with-postsync", "with a PostSync hook behind it, the sync waits for the last wave and fails", "Failed", True, lambda v: ("web", "v2") not in v["serving"])
    case("article", "unknown-kind", "an unknown kind: Failed before the start, the SyncFail hook does not run, version 1 is untouched", "Failed", False, lambda v: v == {"config": "v1", "api": "v1", "web": "v1", "serving": old})
    case("article", "bad-value", "`replicas: two` passes the dry run: config applied, migration run, and the sync fails only at wave 2", "Failed", True, lambda v: (v["config"], v["api"]) == ("v2", "v2"))
    check("article", "in that sync the migration had run", results(twos["bad-value"]).get(("Job", "migrate-v2"), {}).get("hookPhase") == "Succeeded", table(twos["bad-value"]))
    says = until(lambda: state("postsync"), ("Synced", "Healthy"))
    check("article", "after the failed smoke test the app still shows Synced and Healthy", says == ("Synced", "Healthy"), says)

    # ---- mistakes that show no error -----------------------------------------------------------------------------------
    print("\nMistakes that show no error")
    for ns in ("spelling", "waves", "unquoted", "policies", "plain-job"):
        cluster.kubectl("create", "namespace", ns)
    waves = [job("first", "Sync", "one"), config("v1", "minus", "-1"), config("v1", "zero", "0"), job("last", "Sync", "1")]
    plain = job("migrate")
    left = [job("default", "PostSync"), job("succeeded", "PostSync", **{POLICY: "HookSucceeded"}), job("failed", "PostSync", **{POLICY: "HookFailed"}), job("generated-", "PostSync", generate=True)]
    unquoted = json.dumps(config("v1", "number")).replace('"-1"', "1")
    commit = cluster.commit({**files("spelling", [job("check", "Presync"), config("v1")]), **files("waves", waves), "unquoted/all.yaml": unquoted, **files("policies", left), **files("plain-job", [plain])}, "mistakes")
    for ns in ("spelling", "waves", "unquoted", "policies", "plain-job"):
        cluster.app(ns, ns, ns)
    with ThreadPoolExecutor(8) as pool:
        spelling, wave, number, policies, plain_job = pool.map(lambda ns: cluster.sync(ns, commit), ("spelling", "waves", "unquoted", "policies", "plain-job"))
    check("article", "`hook: Presync` with a small s: the Job is never created, not in the result, and the app is Synced", phase(spelling) == "Succeeded" and "check" not in jobs("spelling")
          and ("Job", "check") not in results(spelling) and until(lambda: state("spelling")[0], "Synced") == "Synced", (phase(spelling), table(spelling), state("spelling")))
    names = [r["name"] for r in wave["operationState"]["syncResult"]["resources"]]
    check("article", '`sync-wave: "one"` counts as wave 0, without a warning', phase(wave) == "Succeeded" and names[0] == "minus" and names[-1] == "last" and "one" not in wave["operationState"]["message"], (names, wave["operationState"]["message"]))
    said = json.dumps(number["operationState"])
    check("article", "a wave without quotes is refused: contains non-string value in the map", phase(number) != "Succeeded" and "contains non-string value in the map" in said, said)
    before = {n: j["metadata"]["uid"] for n, j in jobs("policies").items()}
    again = cluster.sync("policies", commit)
    after = {n: j["metadata"]["uid"] for n, j in jobs("policies").items()}
    show("Jobs left after two syncs", *sorted(after))
    check("article", "no policy: the latest Job is left. HookSucceeded: nothing", "default" in after and before["default"] != after["default"] and "succeeded" not in after, (before, after))
    check("article", "HookFailed: the first Job is left and didn't run again, and Argo CD reports it as Succeeded", before["failed"] == after["failed"] and results(again).get(("Job", "failed"), {}).get("hookPhase") == "Succeeded", (before, after, table(again)))
    check("article", "generateName: both Jobs are left, one more on each sync", len([n for n in after if n.startswith("generated-")]) == 2, after)
    commit = cluster.commit(files("plain-job", [job("migrate", image="app:v2")]), "a changed Job")
    changed = cluster.sync("plain-job", commit)
    check("article", "a plain Job can't be changed: the next release fails with `field is immutable`", phase(changed) == "Failed" and "field is immutable" in json.dumps(changed["operationState"]), changed["operationState"])
    old_job = jobs("plain-job")["migrate"]["metadata"]["uid"]
    commit = cluster.commit(files("plain-job", [job("migrate", "Sync", image="app:v2")]), "the same name, now a hook")
    hooked = cluster.sync("plain-job", commit)
    now = jobs("plain-job")
    check("article", "made a hook with the same name, the sync succeeds, the old Job is deleted and the new one does not run", phase(hooked) == "Succeeded" and "migrate" not in now, (phase(hooked), old_job, list(now), table(hooked)))
    ran = cluster.sync("plain-job", commit)
    check("article", "it runs on the next sync", phase(ran) == "Succeeded" and "migrate" in jobs("plain-job") and jobs("plain-job")["migrate"]["metadata"]["uid"] != old_job, table(ran))


if __name__ == "__main__":
    with ArgoCD() as cluster:
        main(cluster)
    finish("anything inside a pod, such as the password check, the migration and the smoke test themselves (this test decides which one fails), the times of a sync,",
           "automated sync with its retries and self-heal, rollbacks, app of apps, and the PreSync hook that needs its own app's config.")
