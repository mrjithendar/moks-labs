"""The canary check of the article on Terraform state, with terraform_data only: no provider, account or network."""
import json
import os
import subprocess
import sys
import tempfile

CANARY = "CANARY-7f3a91"
CONFIG = """variable "db_password" {
  type      = string
  sensitive = true
%s  default   = "%s"
}

resource "terraform_data" "app" {
  input = var.db_password
}

%s"""
OUTPUT = """output "password" {
  value     = terraform_data.app.output
  sensitive = true
}
"""
failed = 0


def check(words, ok, seen=""):
    global failed
    failed += not ok
    print(f"{'ok    ' if ok else 'NOT OK'}  {words}" + ("" if ok else f"\n        seen: {str(seen)[-600:]!r}"))


def terraform(folder, *args):
    env = {**os.environ, "TF_IN_AUTOMATION": "1", "CHECKPOINT_DISABLE": "1"}
    r = subprocess.run(["terraform", *args], cwd=folder, env=env, capture_output=True, text=True, timeout=300)
    return r.returncode, r.stdout, r.stderr


def folder(ephemeral, output=""):
    d = tempfile.mkdtemp()
    with open(f"{d}/main.tf", "w") as f:
        f.write(CONFIG % ("  ephemeral = true\n" if ephemeral else "", CANARY, output))
    code, out, err = terraform(d, "init", "-no-color", "-input=false")
    if code:
        sys.exit(f"terraform init failed: {err or out}")
    return d


version = json.loads(terraform(".", "version", "-json")[1])["terraform_version"]
print(f"Terraform {version}")

d = folder(ephemeral=False, output=OUTPUT)
code, plan, err = terraform(d, "plan", "-out=tfplan", "-no-color", "-input=false")
check("the plan on screen says (sensitive value) and not the canary", code == 0 and "(sensitive value)" in plan and CANARY not in plan, plan + err)
code, out, err = terraform(d, "apply", "-no-color", "-input=false", "tfplan")
check("the apply works and doesn't print the canary", code == 0 and CANARY not in out, out + err)
check("terraform show -json finds it in the state", CANARY in terraform(d, "show", "-json")[1])
check("terraform show -json tfplan finds it in the saved plan", CANARY in terraform(d, "show", "-json", "tfplan")[1])
lines = sum(CANARY in line for line in open(f"{d}/terraform.tfstate"))
check("terraform.tfstate holds it as plain text", lines > 0, lines)
print(f"        on {lines} lines (one of them from this test's extra output)")
check("a raw search of the plan file finds nothing: the trap", CANARY.encode() not in open(f"{d}/tfplan", "rb").read())
_, shown, _ = terraform(d, "output", "-no-color")
_, raw, _ = terraform(d, "output", "-raw", "password")
_, as_json, _ = terraform(d, "output", "-json")
check("terraform output hides it, -raw and -json print it", CANARY not in shown and raw == CANARY and CANARY in as_json, (shown, raw))

code, out, err = terraform(folder(ephemeral=True), "plan", "-no-color", "-input=false")
check("an ephemeral value is refused where it would be stored", code != 0 and "Invalid use of ephemeral value" in out + err, out + err)

print(f"\n{failed} of the checks differ" if failed else "\nEvery check matches")
print("Not tested: write-only arguments of a real provider, which need the AWS provider and an account.")
sys.exit(bool(failed))
