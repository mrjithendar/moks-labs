import json, os, subprocess, sys, tempfile, re

MAIN_TF = r'''
variable "postgres_databases" {
  type = map(object({
    namespace        = string
    connection_limit = optional(number, 50) # default 50 as stated in the article's comment
  }))
  validation {
    condition     = alltrue([for name in keys(var.postgres_databases) : can(regex("^[a-z][a-z0-9_]{0,47}$", name))])
    error_message = "Database names: lower case letters, digits and _, starting with a letter, at most 48 characters."
  }
  validation {
    condition     = length(setintersection(keys(var.postgres_databases),
                    ["app", "postgres", "streaming_replica", "cnpg_pooler_pgbouncer", "template0", "template1"])) == 0
    error_message = "app, postgres, streaming_replica, cnpg_pooler_pgbouncer, template0 and template1 are reserved."
  }
}

locals {
  postgres_tenants = {
    cluster = {
      roles = [for name, db in var.postgres_databases : {
        name            = name
        ensure          = "present"
        login           = true
        inherit         = true
        connectionLimit = db.connection_limit        # default 50
        passwordSecret  = { name = "db-${name}" }
      }]
    }
    databases = [for name, db in var.postgres_databases : {
      name                  = name
      owner                 = name
      ensure                = "present"
      databaseReclaimPolicy = "retain"
    }]
  }
}

output "tenants" {
  value = local.postgres_tenants
}
'''

fails = 0
def check(ok, msg, detail=""):
    global fails
    if ok:
        print("ok     ", msg)
    else:
        fails += 1
        print("NOT OK ", msg, ("-> " + detail) if detail else "")

work = tempfile.mkdtemp(dir=os.environ.get("TMPDIR", "/tmp"))
with open(os.path.join(work, "main.tf"), "w") as f:
    f.write(MAIN_TF)
env = dict(os.environ, TF_IN_AUTOMATION="1", TF_INPUT="0", CHECKPOINT_DISABLE="1",
           TF_DATA_DIR=os.path.join(work, ".tfdata"))

def tf(*args):
    return subprocess.run(["terraform", *args], cwd=work, env=env, capture_output=True, text=True, timeout=90)

print(tf("version").stdout.strip().splitlines()[0])
r = tf("init", "-no-color", "-backend=false")
if r.returncode != 0:
    print(r.stdout, r.stderr)
    print("NOT OK  terraform init failed")
    sys.exit(1)

counter = [0]
def run_case(dbs):
    counter[0] += 1
    vf = "case%d.tfvars.json" % counter[0]
    with open(os.path.join(work, vf), "w") as f:
        json.dump({"postgres_databases": dbs}, f)
    r = tf("apply", "-no-color", "-auto-approve", "-var-file=" + vf)
    text = (r.stdout + r.stderr).replace("\u2502", " ")
    text = re.sub(r"\s+", " ", text)
    tenants = None
    if r.returncode == 0:
        o = tf("output", "-json", "tenants")
        tenants = json.loads(o.stdout)
    return r.returncode, text, tenants

MSG_NAME = "Database names: lower case letters, digits and _, starting with a letter, at most 48 characters."
MSG_RES = "app, postgres, streaming_replica, cnpg_pooler_pgbouncer, template0 and template1 are reserved."

# the article's own map
article_map = {
    "jithendar": {"namespace": "jithendar"},
    "moks": {"namespace": "moks"},
    "registry": {"namespace": "harbor"},
    "shipping": {"namespace": "roboshop-ai"},
}
rc, text, t = run_case(article_map)
check(rc == 0, "the article's four-application map passes both validations", text[:300])
if t:
    roles = t["cluster"]["roles"]
    dbs = t["databases"]
    check([r["name"] for r in roles] == ["jithendar", "moks", "registry", "shipping"], "one role per application", str(roles))
    check(all(r["login"] is True and r["inherit"] is True and r["ensure"] == "present" for r in roles), "roles are present, login and inherit")
    check(all(r["connectionLimit"] == 50 for r in roles), "connection limit defaults to 50", str([r["connectionLimit"] for r in roles]))
    check(all(r["passwordSecret"] == {"name": "db-" + r["name"]} for r in roles), "each role reads its password from Secret db-<name>")
    check([d["name"] for d in dbs] == [r["name"] for r in roles] and all(d["owner"] == d["name"] for d in dbs), "one database per application, owned by its own role", str(dbs))
    check(all(d["databaseReclaimPolicy"] == "retain" and d["ensure"] == "present" for d in dbs), "databases use databaseReclaimPolicy retain")

rc, text, t = run_case({"moks": {"namespace": "moks", "connection_limit": 120}, "shipping": {"namespace": "x"}})
check(rc == 0 and t is not None and [r["connectionLimit"] for r in t["cluster"]["roles"]] == [120, 50],
      "connection_limit can be raised per application (120 and default 50)", text[:300])

# valid edge names
for name in ["a", "moks_2", "a" + "b" * 47]:
    rc, text, _ = run_case({name: {"namespace": "n"}})
    check(rc == 0, "name accepted: %r (%d chars)" % (name[:12], len(name)), text[:300])

# invalid names
bad = {"Moks": "capital letter", "1moks": "starts with a digit", "my-db": "contains a dash",
       "_moks": "starts with underscore", "a" + "b" * 48: "49 characters"}
for name, why in bad.items():
    rc, text, _ = run_case({name: {"namespace": "n"}})
    check(rc != 0 and MSG_NAME in text, "name refused with the article's message (%s)" % why, text[:300])

# reserved names
for name in ["app", "postgres", "streaming_replica", "cnpg_pooler_pgbouncer", "template0", "template1"]:
    rc, text, _ = run_case({"moks": {"namespace": "m"}, name: {"namespace": "n"}})
    check(rc != 0 and MSG_RES in text, "reserved name refused: %s" % name, text[:300])

print("failures:", fails)
sys.exit(1 if fails else 0)
