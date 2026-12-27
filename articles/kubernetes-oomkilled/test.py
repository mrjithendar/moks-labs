import json, os, shutil, subprocess, sys, tempfile

SCRIPT = r'''#!/usr/bin/env bash
# Says who ended each container in a namespace: its own memory limit, the node, or something else.
# Usage: ./why-killed.sh NAMESPACE        Needs kubectl and jq. It only reads.
set -euo pipefail
ns=${1:?usage: $0 NAMESPACE}
oom=$(kubectl get events -A --field-selector reason=SystemOOM -o json)
kubectl get pods -n "$ns" -o json | jq -r --argjson oom "$oom" '
  def secs: sub("\\.[0-9]+"; "") | fromdateiso8601;
  def node_oom($node; $t): any($oom.items[]; .involvedObject.name == $node
      and ((.firstTimestamp // .eventTime | secs) - 30 <= $t) and ((.lastTimestamp // .eventTime | secs) + 30 >= $t));
  .items[] | . as $pod | .metadata.name as $name |
  if .status.reason == "Evicted" then
    [$name, "-", "Evicted", "-", (if .status.message | test("memory") then "NODE: evicted by the kubelet, memory was low" else "evicted, but not for memory" end)]
  else
    (.spec.initContainers // []) + .spec.containers | .[] | . as $c
    | (($pod.status.initContainerStatuses // []) + ($pod.status.containerStatuses // []) | map(select(.name == $c.name)) | .[0]) as $s
    | ($s.state.terminated // $s.lastState.terminated) as $t | select($t != null and $t.exitCode != 0)
    | ($c.resources.limits.memory // $pod.spec.resources.limits.memory // "none") as $limit
    | [$name, $c.name, "\($t.reason) \($t.exitCode)", $limit,
       (if $t.exitCode == 137 and node_oom($pod.spec.nodeName; $t.finishedAt | secs) then "NODE: ran out of memory at that moment"
        elif $t.reason == "OOMKilled" and $limit == "none" then "NODE: this container has no limit to hit"
        elif $t.reason == "OOMKilled" then "LIMIT: went over its own limit"
        elif $t.exitCode == 137 then "UNCLEAR: killed, reason not recorded. Read the kernel log"
        else "APP: ended by itself or by a signal. Read its log" end)]
  end | @tsv' | awk -F'\t' 'BEGIN { f = "%-32s %-10s %-14s %-7s %s\n"; printf f, "POD", "CONTAINER", "LAST END", "LIMIT", "WHO ENDED IT" } { printf f, $1, $2, $3, $4, $5 }'
'''

RULE = '''groups:
  - name: memory
    rules:
      - alert: ContainerOOMKilled
        expr: |
          increase(kube_pod_container_status_restarts_total[10m]) > 0
          and on (namespace, pod, container)
          kube_pod_container_status_last_terminated_reason{reason="OOMKilled"} == 1
        annotations:
          summary: "{{ $labels.namespace }}/{{ $labels.pod }} ({{ $labels.container }}) was OOMKilled"
'''

fails = 0


def check(ok, what, seen=""):
    global fails
    if ok:
        print("ok     ", what)
    else:
        fails += 1
        print("NOT OK ", what, "| seen:", seen)


def mk(name, node, cname, limit, reason, code, fin, where="lastState", init=False, podlimit=None):
    res = {"limits": {"memory": limit}} if limit else {}
    c = {"name": cname, "resources": res}
    term = {"terminated": {"reason": reason, "exitCode": code, "finishedAt": fin}}
    st = {"name": cname, "state": {}, "lastState": {}}
    st[where] = term
    spec = {"nodeName": node}
    if podlimit:
        spec["resources"] = {"limits": {"memory": podlimit}}
    status = {}
    main = {"name": "app", "resources": {}}
    mainst = {"name": "app", "state": {"running": {}}}
    if init:
        spec["initContainers"] = [c]
        spec["containers"] = [main]
        status["initContainerStatuses"] = [st]
        status["containerStatuses"] = [mainst]
    else:
        spec["containers"] = [c]
        status["containerStatuses"] = [st]
    return {"metadata": {"name": name}, "spec": spec, "status": status}


def evicted(name, msg):
    return {"metadata": {"name": name}, "spec": {"nodeName": "n2", "containers": [{"name": "app"}]},
            "status": {"reason": "Evicted", "message": msg}}


def ev(node, first, last, event_time=None):
    return {"involvedObject": {"name": node}, "reason": "SystemOOM",
            "firstTimestamp": first, "lastTimestamp": last, "eventTime": event_time}


T = "2026-12-26T10:00:"
pods = [
    mk("limit-128", "n2", "app", "128Mi", "OOMKilled", 137, T + "30Z"),
    mk("limit-256", "n2", "app", "256Mi", "OOMKilled", 137, T + "31Z"),
    mk("limit-64", "n2", "app", "64Mi", "OOMKilled", 137, T + "32Z"),
    mk("node-heap", "n2", "app", "512Mi", "Error", 139, T + "33Z"),
    mk("probe-kill", "n2", "app", "64Mi", "Error", 137, T + "34Z"),
    mk("node-victim", "n1", "app", None, "Error", 137, T + "12Z"),
    mk("stale-event", "n3", "app", None, "Error", 137, "2026-12-26T10:05:00Z"),
    mk("eventtime-only", "n4", "app", None, "Error", 137, T + "20Z"),
    mk("other-node", "n5", "app", "64Mi", "Error", 137, T + "12Z"),
    mk("nolimit-oom", "n2", "app", None, "OOMKilled", 137, T + "40Z"),
    mk("podlevel", "n2", "app", None, "OOMKilled", 137, T + "41Z", podlimit="256Mi"),
    mk("init-oom", "n2", "setup", "128Mi", "OOMKilled", 137, T + "42Z", init=True),
    mk("clean", "n2", "app", "64Mi", "Completed", 0, T + "43Z"),
    mk("now-dead", "n2", "app", "64Mi", "Error", 1, T + "44Z", where="state"),
    mk("oom-in-node-event", "n1", "app", "64Mi", "OOMKilled", 137, T + "05Z"),
    evicted("evict-mem", "The node was low on resource: memory. Threshold quantity: 500Mi"),
    evicted("evict-disk", "The node was low on resource: ephemeral-storage."),
]
events = [
    ev("n1", T + "10Z", T + "10Z"),
    ev("n3", T + "00Z", T + "00Z"),
    ev("n4", None, None, "2026-12-26T10:00:00.500000Z"),
]

base = tempfile.mkdtemp(dir=os.environ.get("TMPDIR"))
try:
    fix = os.path.join(base, "fix")
    bindir = os.path.join(base, "bin")
    os.makedirs(fix)
    os.makedirs(bindir)
    json.dump({"items": pods}, open(os.path.join(fix, "pods.json"), "w"))
    json.dump({"items": events}, open(os.path.join(fix, "events.json"), "w"))
    # fake kubectl: serves fixture JSON instead of asking a cluster
    k = os.path.join(bindir, "kubectl")
    open(k, "w").write('#!/usr/bin/env bash\ncase "$2" in\n events) cat "$FIX/events.json";;\n pods) cat "$FIX/pods.json";;\n *) exit 2;;\nesac\n')
    os.chmod(k, 0o755)
    sp = os.path.join(base, "why-killed.sh")
    open(sp, "w").write(SCRIPT)
    os.chmod(sp, 0o755)
    rp = os.path.join(base, "rules.yml")
    open(rp, "w").write(RULE)

    for cmd in (["bash", "--version"], ["jq", "--version"], ["promtool", "--version"]):
        r = subprocess.run(cmd, capture_output=True, text=True)
        print((r.stdout or r.stderr).splitlines()[0])

    env = dict(os.environ, PATH=bindir + os.pathsep + os.environ["PATH"], FIX=fix)
    r = subprocess.run(["bash", sp, "demo"], capture_output=True, text=True, env=env, timeout=60)
    print(r.stdout)
    print(r.stderr)
    check(r.returncode == 0, "script runs to the end on fixture data", "exit %s" % r.returncode)
    lines = r.stdout.splitlines()
    rows = {}
    for l in lines[1:]:
        if l.split():
            rows[l.split()[0]] = l

    check(lines[:1] == ["POD                              CONTAINER  LAST END       LIMIT   WHO ENDED IT"],
          "header matches the article", lines[:1])
    exact = [
        "limit-128                        app        OOMKilled 137  128Mi   LIMIT: went over its own limit",
        "limit-256                        app        OOMKilled 137  256Mi   LIMIT: went over its own limit",
        "limit-64                         app        OOMKilled 137  64Mi    LIMIT: went over its own limit",
        "node-heap                        app        Error 139      512Mi   APP: ended by itself or by a signal. Read its log",
        "probe-kill                       app        Error 137      64Mi    UNCLEAR: killed, reason not recorded. Read the kernel log",
    ]
    for e in exact:
        n = e.split()[0]
        check(rows.get(n) == e, "row %s is printed exactly as in the article" % n, rows.get(n))

    expect = [
        ("node-victim", "Error 137", "none", "NODE: ran out of memory at that moment"),
        ("stale-event", "Error 137", "none", "UNCLEAR: killed, reason not recorded. Read the kernel log"),
        ("eventtime-only", "Error 137", "none", "NODE: ran out of memory at that moment"),
        ("other-node", "Error 137", "64Mi", "UNCLEAR: killed, reason not recorded. Read the kernel log"),
        ("nolimit-oom", "OOMKilled 137", "none", "NODE: this container has no limit to hit"),
        ("podlevel", "OOMKilled 137", "256Mi", "LIMIT: went over its own limit"),
        ("init-oom", "OOMKilled 137", "128Mi", "LIMIT: went over its own limit"),
        ("now-dead", "Error 1", "64Mi", "APP: ended by itself or by a signal. Read its log"),
        ("oom-in-node-event", "OOMKilled 137", "64Mi", "NODE: ran out of memory at that moment"),
        ("evict-mem", "Evicted", "-", "NODE: evicted by the kubelet, memory was low"),
        ("evict-disk", "Evicted", "-", "evicted, but not for memory"),
    ]
    for name, last, limit, verdict in expect:
        l = rows.get(name, "")
        check(l.endswith(verdict) and last in l and (" " + limit + " ") in l,
              "%s: %s, limit %s -> %s" % (name, last, limit, verdict), l or "no row")
    check("init-oom" in rows and rows["init-oom"].split()[1] == "setup",
          "init container is listed under its own name", rows.get("init-oom"))
    check("clean" not in rows, "a container that ended with exit 0 gets no row", rows.get("clean"))

    r2 = subprocess.run(["promtool", "check", "rules", rp], capture_output=True, text=True, timeout=60)
    print(r2.stdout, r2.stderr)
    check(r2.returncode == 0, "promtool accepts the ContainerOOMKilled rule", r2.stdout + r2.stderr)
finally:
    shutil.rmtree(base, ignore_errors=True)

sys.exit(1 if fails else 0)
