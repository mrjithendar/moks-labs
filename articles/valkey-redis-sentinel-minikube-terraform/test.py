import hashlib, json, os, subprocess, sys, tempfile

TMP = tempfile.mkdtemp(dir=os.environ.get("TMPDIR"))
os.environ["TF_IN_AUTOMATION"] = "1"
os.environ["CHECKPOINT_DISABLE"] = "1"
fails = 0


def check(ok, what, detail=""):
    global fails
    if not ok:
        fails += 1
    print(("ok     " if ok else "NOT OK ") + what + ("" if ok or not detail else " -- " + detail))


def run(cmd, cwd=None, inp=None):
    try:
        return subprocess.run(cmd, cwd=cwd, input=inp, capture_output=True, text=True, timeout=120)
    except Exception as e:
        return subprocess.CompletedProcess(cmd, 99, "", str(e))


def write(path, text):
    os.makedirs(os.path.dirname(path), exist_ok=True)
    with open(path, "w") as f:
        f.write(text)


print("python", sys.version.split()[0])
for c in (["terraform", "version"], ["helm", "version", "--short"]):
    print(run(c).stdout.splitlines()[:1])

# ---------------------------------------------------------------- 1. post-renderer
POST = r"""#!/bin/sh
# deploy/minikube/redis/postrender-haproxy.sh
set -eu
awk '
  { print }
  /^[[:space:]]*timeout server 30s[[:space:]]*$/ {
    match($0, /^[[:space:]]*/)
    printf "%stimeout tunnel 1h\n", substr($0, 1, RLENGTH)
    n++
  }
  END { if (n == 0) { print "postrender-haproxy.sh: \"timeout server 30s\" not found in the rendered chart" > "/dev/stderr"; exit 1 } }
'
"""
script = os.path.join(TMP, "postrender-haproxy.sh")
write(script, POST)

sample = "backend valkey\n    timeout client 30s\n    timeout server 30s\n    server a 127.0.0.1:6379\n"
r = run(["dash", script], inp=sample)
want = "backend valkey\n    timeout client 30s\n    timeout server 30s\n    timeout tunnel 1h\n    server a 127.0.0.1:6379\n"
check(r.returncode == 0 and r.stdout == want,
      "post-renderer inserts 'timeout tunnel 1h' right after 'timeout server 30s' with the same indentation",
      "rc=%s out=%r err=%r" % (r.returncode, r.stdout, r.stderr))
check(r.stdout.count("timeout tunnel") == 1, "post-renderer adds the line once, not after 'timeout client 30s'")

r = run(["dash", script], inp="x\n\ttimeout server 30s\ny\n")
check(r.stdout == "x\n\ttimeout server 30s\n\ttimeout tunnel 1h\ny\n",
      "post-renderer copies tab indentation too", repr(r.stdout))

r = run(["dash", script], inp="backend valkey\n    timeout server 60s\n")
check(r.returncode == 1 and 'timeout server 30s" not found' in r.stderr,
      "post-renderer fails with exit 1 and a message when 'timeout server 30s' is missing",
      "rc=%s err=%r" % (r.returncode, r.stderr))

# ---------------------------------------------------------------- 2. Terraform ACL lines
TF = r'''
variable "redis_tenants" {
  type = map(object({ namespace = string, databases = list(number) }))
  default = {
    practice = { namespace = "jithendar", databases = [1] }
    harbor   = { namespace = "harbor", databases = [2, 3, 4, 5] }
    roboshop = { namespace = "roboshop-ai", databases = [6] }
  }
}

locals {
  redis_tenant_acl = { for name, t in var.redis_tenants : name =>
    "~* &* +@all -@admin -flushall -swapdb db=${join(",", t.databases)}"
  }
  passwords = { practice = "demo-pw-one", harbor = "demo-pw-two", roboshop = "demo-pw-three" }
  redis_values = { config = { extraConfig = ["appendonly yes", "appendfsync everysec", "databases 32"] } }

  redis_acl_lines = concat(
    [],
    [for name, acl in local.redis_tenant_acl :
      "user ${name} on #${sha256(local.passwords[name])} ${acl}"],
  )

  redis_overrides = {
    config         = { extraConfig = concat(local.redis_values.config.extraConfig, local.redis_acl_lines) }
    podAnnotations = { "checksum/acl" = sha1(join("\n", local.redis_acl_lines)) }
  }
}

output "acl" { value = local.redis_tenant_acl }
output "lines" { value = local.redis_acl_lines }
output "overrides" { value = local.redis_overrides }
'''
tfdir = os.path.join(TMP, "tf")
write(os.path.join(tfdir, "main.tf"), TF)
ri = run(["terraform", "init", "-input=false", "-no-color"], cwd=tfdir)
ra = run(["terraform", "apply", "-auto-approve", "-input=false", "-no-color"], cwd=tfdir) if ri.returncode == 0 else ri
ro = run(["terraform", "output", "-json"], cwd=tfdir) if ra.returncode == 0 else ra
if ro.returncode != 0:
    check(False, "terraform evaluates the article's ACL expressions", (ri.stdout + ra.stdout + ra.stderr + ro.stderr)[-600:])
else:
    out = json.loads(ro.stdout)
    acl = out["acl"]["value"]
    exp = {
        "practice": "~* &* +@all -@admin -flushall -swapdb db=1",
        "harbor": "~* &* +@all -@admin -flushall -swapdb db=2,3,4,5",
        "roboshop": "~* &* +@all -@admin -flushall -swapdb db=6",
    }
    check(acl == exp, "ACL rule per tenant is '~* &* +@all -@admin -flushall -swapdb db=<databases>'", repr(acl))
    pw = {"practice": "demo-pw-one", "harbor": "demo-pw-two", "roboshop": "demo-pw-three"}
    lines = ["user %s on #%s %s" % (n, hashlib.sha256(pw[n].encode()).hexdigest(), exp[n]) for n in sorted(exp)]
    check(out["lines"]["value"] == lines, "user lines hold the SHA-256 of the password, never the password", repr(out["lines"]["value"]))
    check(all(p not in " ".join(out["lines"]["value"]) for p in pw.values()), "no plain password appears in the user lines")
    ov = out["overrides"]["value"]
    check(ov["podAnnotations"]["checksum/acl"] == hashlib.sha1("\n".join(lines).encode()).hexdigest(),
          "checksum/acl is the SHA-1 of the user lines joined by newlines", repr(ov["podAnnotations"]))
    check(ov["config"]["extraConfig"] == ["appendonly yes", "appendfsync everysec", "databases 32"] + lines,
          "concat keeps the chart's extraConfig and appends the user lines", repr(ov["config"]))

# ---------------------------------------------------------------- 3. Helm: a list replaces
chart = os.path.join(TMP, "demo")
write(os.path.join(chart, "Chart.yaml"), "apiVersion: v2\nname: demo\nversion: 0.1.0\n")
write(os.path.join(chart, "values.yaml"), "config:\n  extraConfig:\n    - appendonly yes\n    - databases 32\n")
write(os.path.join(chart, "templates", "cm.yaml"),
      "apiVersion: v1\nkind: ConfigMap\nmetadata:\n  name: demo\ndata:\n  extra: |\n{{ join \"\\n\" .Values.config.extraConfig | indent 4 }}\n")
write(os.path.join(TMP, "only-users.yaml"), "config:\n  extraConfig:\n    - user practice on nopass ~* +@all\n")
write(os.path.join(TMP, "both.yaml"), "config:\n  extraConfig:\n    - appendonly yes\n    - databases 32\n    - user practice on nopass ~* +@all\n")
r1 = run(["helm", "template", "demo", chart, "-f", os.path.join(TMP, "only-users.yaml")])
check(r1.returncode == 0 and "user practice" in r1.stdout and "appendonly yes" not in r1.stdout and "databases 32" not in r1.stdout,
      "passing only the user lines to Helm wipes 'appendonly yes' and the rest (a list replaces, it does not merge)",
      (r1.stdout + r1.stderr)[-400:])
r2 = run(["helm", "template", "demo", chart, "-f", os.path.join(TMP, "both.yaml")])
check(r2.returncode == 0 and "user practice" in r2.stdout and "appendonly yes" in r2.stdout and "databases 32" in r2.stdout,
      "passing the concatenated list keeps the defaults and adds the users", (r2.stdout + r2.stderr)[-400:])

# ---------------------------------------------------------------- 4. values.yaml and the article's pytest assertions
VALUES_YAML = r'''fullnameOverride: valkey
architecture: replication
replicaCount: 2                         # 3 on Minikube; see "What two pods cost"

auth:
  enabled: true
  existingSecret: valkey-users          # written by redis.tf
  existingSecretPasswordKey: default    # the admin user

sentinel:
  enabled: true
  config:
    announceHostnames: true             # stable DNS names; keeps Istio on mTLS
  masterName: mk4
  quorum: 2
  downAfterMilliseconds: 5000           # chart default 1500
  failoverTimeout: 30000
  parallelSyncs: 1
  valkeyShutdownWaitFailover: true      # primary hands over before it stops
  preStop:
    enabled: true
  masterProxy:
    enabled: true                       # the HAProxy sidecar

persistence:
  enabled: true
  storageClass: local-path              # node-pinned volumes
  size: 2Gi

persistentVolumeClaimRetentionPolicy:
  enabled: true
  whenDeleted: Retain
  whenScaled: Retain

affinity:
  podAntiAffinity:
    requiredDuringSchedulingIgnoredDuringExecution:
      - topologyKey: kubernetes.io/hostname   # all mk4 nodes are in one zone
        labelSelector:
          matchLabels:
            app.kubernetes.io/name: valkey
            app.kubernetes.io/instance: valkey

pdb:
  enabled: true
  minAvailable: 1                       # 2 would block every drain with two pods

terminationGracePeriodSeconds: 60

podAnnotations:
  proxy.istio.io/config: |
    holdApplicationUntilProxyStarts: true
    terminationDrainDuration: 45s
config:
  maxMemory: 512mb
  maxMemoryPolicy: volatile-lru
  save: "3600 1 300 100 60 10000"
  extraConfig:
    - databases 32
    - appendonly yes
    - appendfsync everysec
    - aof-use-rdb-preamble yes
    - repl-diskless-sync yes
    - repl-diskless-sync-delay 2
    - repl-backlog-size 64mb
    - lazyfree-lazy-eviction yes
    - lazyfree-lazy-expire yes
    - lazyfree-lazy-server-del yes
    - lazyfree-lazy-user-del yes
    - replica-lazy-flush yes
    - tcp-keepalive 60
    - maxclients 2000
    - slowlog-log-slower-than 10000
    - enable-debug-command no
    - enable-module-command no
'''
dump = os.path.join(TMP, "dump")
write(os.path.join(dump, "Chart.yaml"), "apiVersion: v2\nname: dump\nversion: 0.1.0\n")
write(os.path.join(dump, "templates", "cm.yaml"),
      "apiVersion: v1\nkind: ConfigMap\nmetadata:\n  name: dump\ndata:\n  values.json: {{ .Values | toJson | quote }}\n")
vf = os.path.join(TMP, "valkey-values.yaml")
write(vf, VALUES_YAML)
rd = run(["helm", "template", "dump", dump, "-f", vf])
VALUES = {}
try:
    for ln in rd.stdout.splitlines():
        if ln.startswith("  values.json: "):
            VALUES = json.loads(json.loads(ln[len("  values.json: "):]))
except Exception as e:
    print("could not read values:", e)
check(bool(VALUES), "the article's values.yaml snippets parse", (rd.stdout + rd.stderr)[-300:])


def test_sentinel_fails_over_and_the_master_proxy_hides_it():
    assert VALUES['architecture'] == 'replication' and VALUES['replicaCount'] == 2
    s = VALUES['sentinel']
    assert s['enabled'] and s['quorum'] == 2 and s['masterProxy']['enabled']
    assert s['valkeyShutdownWaitFailover'] and s['preStop']['enabled']
    assert VALUES['pdb'] == {'enabled': True, 'minAvailable': 1}


def test_queues_are_never_evicted_and_writes_are_durable():
    assert VALUES['config']['maxMemoryPolicy'] == 'volatile-lru'
    extra = VALUES['config']['extraConfig']
    assert 'appendonly yes' in extra and 'appendfsync everysec' in extra and 'databases 32' in extra


def test_tenants_are_terraform_variables_not_chart_values():
    assert not any(line.startswith('user ') for line in VALUES['config']['extraConfig'])


for fn in (test_sentinel_fails_over_and_the_master_proxy_hides_it,
           test_queues_are_never_evicted_and_writes_are_durable,
           test_tenants_are_terraform_variables_not_chart_values):
    try:
        fn()
        check(True, "article's pytest %s passes against the shown values" % fn.__name__)
    except Exception as e:
        check(False, "article's pytest %s passes against the shown values" % fn.__name__,
              "%s: %r; replicaCount=%r pdb=%r" % (type(e).__name__, e, VALUES.get('replicaCount'), VALUES.get('pdb')))

v = VALUES
check(v.get('replicaCount') == 2 and v.get('pdb', {}).get('minAvailable') == 1,
      "k3s values run two pods with PDB minAvailable 1", "replicaCount=%r pdb=%r" % (v.get('replicaCount'), v.get('pdb')))
check(v.get('sentinel', {}).get('quorum') == 2 and v.get('sentinel', {}).get('downAfterMilliseconds') == 5000
      and v.get('terminationGracePeriodSeconds') == 60,
      "quorum 2, down-after 5000 ms, grace period 60 s")

print("failures:", fails)
sys.exit(1 if fails else 0)
