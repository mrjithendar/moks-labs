"""What Terraform does with prevent_destroy, create_before_destroy and ignore_changes, with terraform_data only.

"article": the article states it. "open": the article leaves it open, and this run answers it.
"""
import json
import os
import re
import subprocess
import sys
import tempfile
from pathlib import Path

ENV = {**os.environ, "TF_IN_AUTOMATION": "1", "CHECKPOINT_DISABLE": "1", "TF_INPUT": "0"}
failed = 0


def check(kind, words, ok, seen=""):
    global failed
    failed += not ok
    print(f"{'ok    ' if ok else 'NOT OK'}  {kind:<8} {words}" + ("" if ok else f"\n        seen: {str(seen)[-800:]!r}"))


def show(title, lines):
    print(f"        {title}")
    print("".join(f"        | {line}\n" for line in lines), end="")


class Config:
    """One folder with one configuration."""

    def __init__(self, text):
        self.folder = Path(tempfile.mkdtemp())
        self.write(text)
        code, out = self("init")
        if code:
            sys.exit(f"terraform init failed: {out}")

    def write(self, text):
        (self.folder / "main.tf").write_text(text)

    def __call__(self, command, *args):
        r = subprocess.run(["terraform", command, "-no-color", *args], cwd=self.folder, env=ENV, capture_output=True, text=True, timeout=300)
        return r.returncode, r.stdout + r.stderr

    def create(self):
        code, out = self("apply", "-auto-approve")
        if code:
            sys.exit(f"terraform apply failed: {out}")

    def planned(self, *args):
        """The saved plan: address and actions, in the order in which Terraform would do them."""
        (self.folder / "tfplan").unlink(missing_ok=True)
        code, out = self("plan", "-out=tfplan", *args)
        plan = json.loads(self("show", "-json", "tfplan")[1])
        return code, out, {r["address"]: r["change"]["actions"] for r in plan.get("resource_changes", [])}

    def state(self):
        text = (self.folder / "terraform.tfstate").read_text()
        return text, {r["name"]: r["instances"] for r in json.loads(text)["resources"]}


def summary(out):
    return next((line for line in out.splitlines() if line.startswith(("Plan:", "No changes."))), "no summary line")


print(subprocess.run(["terraform", "version"], env=ENV, capture_output=True, text=True).stdout.splitlines()[0])

print("\nprevent_destroy")
VERSION = 'variable "change" {\n  default = "one"\n}\n'
ARCHIVE = """resource "terraform_data" "archive" {
  triggers_replace = var.change
  lifecycle {
    prevent_destroy = true
  }
}
"""
OTHER = 'resource "terraform_data" "other" {}\n'
c = Config(VERSION + ARCHIVE + OTHER)
c.create()
code, out, _ = c.planned("-var=change=two")
check("article", "a change that forces a replacement fails the plan with an error", code == 1 and "Error: Instance cannot be destroyed" in out, (code, out))
show("The error text of this version:", out[out.find("Error:"):].strip().splitlines())
saved = (c.folder / "tfplan").exists()
apply_code, apply_out = c("apply", "tfplan")
check("open", "plan -out still writes a file after that error, but apply refuses it: Cannot apply incomplete plan",
      saved and apply_code == 1 and "Cannot apply incomplete plan" in apply_out, (saved, apply_code, apply_out))
code, out = c("destroy", "-auto-approve")
left = set(c.state()[1])
check("article", "terraform destroy fails while the rule is set", code == 1 and "Instance cannot be destroyed" in out, (code, out))
check("open", "it destroys nothing at all then, the unprotected resource beside it included", left == {"archive", "other"}, left)
c.write(VERSION + OTHER)
code, out, actions = c.planned()
check("article", "with the whole resource block removed, the plan destroys the object, without an error", code == 0 and actions["terraform_data.archive"] == ["delete"], (code, actions))
c("apply", "tfplan")
check("article", "and apply does it, although prevent_destroy was set until then", set(c.state()[1]) == {"other"}, c.state()[1])
for rule in ("prevent_destroy", "create_before_destroy"):
    c.write('variable "keep" {\n  default = true\n}\nresource "terraform_data" "archive" {\n  lifecycle {\n    ' + rule + " = var.keep\n  }\n}\n")
    code, out = c("validate")
    check("article", f"{rule} = var.keep is refused: Variables not allowed", code == 1 and "Variables not allowed" in out, (code, out))

print("\ncreate_before_destroy")
PAIR = """resource "terraform_data" "b" {
  input = %s
}
resource "terraform_data" "a" {
  input = terraform_data.b.id
%s}
"""
RULE = "  lifecycle {\n    create_before_destroy = true\n  }\n"
c = Config(VERSION + PAIR % ("var.change", RULE))
c.create()
_, state = c.state()
check("article", "the rule on A is also recorded in the state for B, whose block doesn't have it", state["a"][0].get("create_before_destroy") is state["b"][0].get("create_before_destroy") is True, state)
_, _, actions = c.planned("-var=change=two")
check("open", "the article's pair as written can't show the rule: a new input is an update in place, so nothing is replaced", ["update"] in actions.values() and all("delete" not in a for a in actions.values()), actions)
orders = {}
for name, rule in (("with", RULE), ("without", "")):
    c = Config(VERSION + (PAIR % ('"b"', rule)).replace('input = "b"', 'input = "b"\n  triggers_replace = var.change').replace("terraform_data.b.id\n", "terraform_data.b.id\n  triggers_replace = var.change\n"))
    c.create()
    _, out, actions = c.planned("-var=change=two")
    _, applied = c("apply", "tfplan")
    steps = [re.sub(r" \[id=.*| \(deposed object \w+\)|\.\.\.", "", line) for line in applied.splitlines() if re.search(r"(Creating|Destroying)\.\.\.", line)]
    orders[name] = (next(line.strip() for line in out.splitlines() if "replacement" in line), actions, steps)
check("article", "with the rule, both are created before anything is destroyed",
      orders["with"][1] == {"terraform_data.a": ["create", "delete"], "terraform_data.b": ["create", "delete"]} and [s.split()[-1] for s in orders["with"][2]] == ["Creating", "Creating", "Destroying", "Destroying"], orders["with"])
check("article", "without it, both are destroyed first", all(a == ["delete", "create"] for a in orders["without"][1].values()) and [s.split()[-1] for s in orders["without"][2]] == ["Destroying", "Destroying", "Creating", "Creating"], orders["without"])
for name, (symbol, _, steps) in orders.items():
    show(f"The plan's symbol {name} the rule, and the order of apply:", [symbol, *steps])

NAMED = """variable "suffix" {
  default = ""
}
resource "terraform_data" "named" {
  input            = "orders${var.suffix}"
  triggers_replace = var.change
  lifecycle {
    create_before_destroy = %s
  }
  provisioner "local-exec" {
    command = "mkdir ${self.input}"
  }
  provisioner "local-exec" {
    when    = destroy
    command = "echo ran >> destroy.log; rmdir ${self.output}"
  }
}
"""
c = Config(VERSION + NAMED % "true")
c.create()
code, out = c("apply", "-auto-approve", "-var=change=two")
named = c.state()[1]["named"]
check("article", "an object with a unique name (here a folder) collides: the new one can't be made while the old one holds the name", code == 1 and "File exists" in out, (code, out))
check("open", "after the collision the state holds both, the new one as tainted and the old one as deposed", len(named) == 2 and named[0].get("status") == "tainted" and "deposed" in named[1], named)
code, out = c("apply", "-auto-approve", "-var=change=two", "-var=suffix=-2")
check("open", "a new name for the new object ends the collision and clears both leftovers", code == 0 and len(c.state()[1]["named"]) == 1, (code, out))
ran = {}
for rule in ("true", "false"):
    c = Config(VERSION + (NAMED % rule).replace("mkdir ${self.input}", "true").replace("; rmdir ${self.output}", ""))
    log = c.folder / "destroy.log"
    c.create()
    c("apply", "-auto-approve", "-var=change=two")
    after_replace = log.exists()
    log.unlink(missing_ok=True)
    c("destroy", "-auto-approve", "-var=change=two")
    ran[rule] = (after_replace, log.exists())
check("article", "a destroy-time provisioner doesn't run in a replacement with the rule, and runs without it", (ran["true"][0], ran["false"][0]) == (False, True), ran)
check("open", "in a plain terraform destroy it runs with the rule too", ran["true"][1] and ran["false"][1], ran)

print("\nignore_changes")
c = Config("""variable "name" {
  default = "one"
}
variable "owner" {
  default = "one"
}
resource "terraform_data" "tagged" {
  input = tomap({ Name = var.name, Owner = var.owner })
  lifecycle {
    ignore_changes = [input["Name"]]
  }
}
resource "terraform_data" "everything" {
  input            = var.name
  triggers_replace = var.name
  lifecycle {
    ignore_changes = all
  }
}
""")
c.create()
_, out, actions = c.planned("-var=name=two")
check("article", "a change to an ignored map key doesn't show, and with all not even one that would replace the object", summary(out).startswith("No changes.") and set(map(tuple, actions.values())) <= {("no-op",)}, (summary(out), actions))
_, out, actions = c.planned("-var=owner=two")
check("article", "a change to another key of the same map does", actions["terraform_data.tagged"] == ["update"], actions)
code, out = c("destroy", "-auto-approve")
check("article", "all doesn't keep Terraform from destroying the object", code == 0 and not c.state()[1], (code, out))
c.write('resource "terraform_data" "x" {\n  count = 1\n  lifecycle {\n    ignore_changes = [count]\n  }\n}\n')
code, out = c("validate")
check("article", "a meta-argument such as count can't be ignored", code == 1 and "Unsupported attribute" in out, (code, out))

print("\nState")
c = Config("""resource "terraform_data" "x" {
  lifecycle {
    prevent_destroy = true
    ignore_changes  = all
  }
}
""")
c.create()
text, _ = c.state()
check("article", "prevent_destroy and ignore_changes are not in the state file", "prevent_destroy" not in text and "ignore_changes" not in text, text)

print(f"\n{failed} of the checks differ" if failed else "\nEvery check matches")
print("Not tested: AWS or any other provider, names that collide there, and drift that somebody makes in the real object.")
sys.exit(bool(failed))
