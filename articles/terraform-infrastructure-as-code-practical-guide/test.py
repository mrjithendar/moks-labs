import os, re, subprocess, sys, tempfile, shutil, json

env = dict(os.environ)
env['CHECKPOINT_DISABLE'] = '1'
# TF_IN_AUTOMATION is deliberately not set: it hides the 'Saved the plan to' hint the article shows.
env.pop('TF_IN_AUTOMATION', None)
fails = 0


def check(name, cond, detail=''):
    global fails
    if cond:
        print('ok   ' + name)
    else:
        fails += 1
        print('NOT OK ' + name + ((' -- saw: ' + detail[-600:]) if detail else ''))


def run(args, cwd, timeout=120):
    p = subprocess.run(args, cwd=cwd, env=env, capture_output=True, text=True, timeout=timeout)
    return p.returncode, p.stdout + p.stderr


root = tempfile.mkdtemp(prefix='tf_', dir=os.environ.get('TMPDIR'))

try:
    rc, out = run(['terraform', 'version', '-json'], root)
    print(out.strip())
    try:
        ver = json.loads(out)['terraform_version']
    except Exception:
        ver = '0'
    print('terraform version', ver)

    # ---- Step 1 (article's bash block, unchanged)
    d1 = os.path.join(root, 'step1')
    os.makedirs(d1)
    script1 = '''cat > main.tf <<'EOF'
resource "terraform_data" "demo" {
  input = "hello"
}
EOF
terraform init -no-color
terraform plan -no-color -out=tfplan
terraform apply -no-color tfplan
terraform state list
'''
    rc, out = run(['bash', '-c', script1], d1)
    print(out)
    check('step 1 commands all succeed', rc == 0, 'rc=%s' % rc)
    check('init says the terraform provider is built in', 'terraform.io/builtin/terraform is built in to Terraform' in out, out)
    check('init says Terraform has been successfully initialized', 'Terraform has been successfully initialized!' in out, out)
    check('plan shows the + create symbol', '  + create' in out, out)
    check('plan shows terraform_data.demo will be created', '# terraform_data.demo will be created' in out, out)
    check('plan summary: 1 to add, 0 to change, 0 to destroy', 'Plan: 1 to add, 0 to change, 0 to destroy.' in out, out)
    check('plan -out writes the plan and prints the apply command', 'Saved the plan to: tfplan' in out and 'terraform apply "tfplan"' in out, out)
    check('apply of saved plan creates the resource', re.search(r'terraform_data\.demo: Creation complete after \d+s \[id=', out) is not None, out)
    check('apply complete: 1 added, 0 changed, 0 destroyed', 'Apply complete! Resources: 1 added, 0 changed, 0 destroyed.' in out, out)
    check('state list prints terraform_data.demo as last line', out.strip().splitlines()[-1].strip() == 'terraform_data.demo', out)

    # plan alone does not carry out changes
    d1b = os.path.join(root, 'step1b')
    os.makedirs(d1b)
    with open(os.path.join(d1b, 'main.tf'), 'w') as f:
        f.write('resource "terraform_data" "demo" {\n  input = "hello"\n}\n')
    run(['terraform', 'init', '-no-color'], d1b)
    rc, out = run(['terraform', 'plan', '-no-color', '-out=tfplan'], d1b)
    rc2, out2 = run(['terraform', 'state', 'list'], d1b)
    # 'state list' on a never-applied folder prints an error about a missing state file; what matters is that no resource is listed and no state file exists
    check('plan -out alone creates nothing (no resource in state, no state file)', 'terraform_data.demo' not in out2 and not os.path.exists(os.path.join(d1b, 'terraform.tfstate')), out2)

    # ---- Step 2 (article's bash block, unchanged)
    script2 = '''cat > main.tf <<'EOF'
variable "environment" {
  type    = string
  default = "dev"

  validation {
    condition     = contains(["dev", "staging", "prod"], var.environment)
    error_message = "environment must be dev, staging or prod."
  }
}

resource "terraform_data" "demo" {
  input = var.environment
}
EOF
terraform init -no-color > /dev/null && terraform apply -no-color -auto-approve > /dev/null; echo "--- second plan"; terraform plan -no-color; echo "--- bad input"; terraform plan -no-color -var environment=qa 2>&1; echo "exit code: $?"
'''
    rc, out = run(['bash', '-c', script2], d1)
    print(out)
    second = out.split('--- second plan')[-1].split('--- bad input')[0]
    bad = out.split('--- bad input')[-1]
    check('second plan prints a Refreshing state line', 'terraform_data.demo: Refreshing state... [id=' in second, second)
    check('second plan says No changes. Your infrastructure matches the configuration.', 'No changes. Your infrastructure matches the configuration.' in second, second)
    check('bad input: Planning failed message', 'Planning failed. Terraform encountered an error while generating this plan.' in bad, bad)
    check('bad input: Error: Invalid value for variable', 'Error: Invalid value for variable' in bad, bad)
    check('bad input: names the offending value var.environment is "qa"', 'var.environment is "qa"' in bad, bad)
    check('bad input: shows the custom error message', 'environment must be dev, staging or prod.' in bad, bad)
    check('bad input: names the validation rule at main.tf:5,3-13', 'This was checked by the validation rule at main.tf:5,3-13.' in bad, bad)
    check('bad input: exit code is 1', 'exit code: 1' in bad, bad)

    # ---- no state entry -> plans a second object
    for fn in os.listdir(d1):
        if fn.startswith('terraform.tfstate'):
            os.remove(os.path.join(d1, fn))
    rc, out = run(['terraform', 'plan', '-no-color'], d1)
    check('with no record in state, plan wants to create the resource again', 'Plan: 1 to add, 0 to change, 0 to destroy.' in out, out)

    # ---- version constraints
    d3 = os.path.join(root, 'ver_bad')
    os.makedirs(d3)
    with open(os.path.join(d3, 'main.tf'), 'w') as f:
        f.write('terraform {\n  required_version = ">= 99.0"\n}\nresource "terraform_data" "demo" {\n  input = "x"\n}\n')
    run(['terraform', 'init', '-no-color'], d3)
    rc, out = run(['terraform', 'plan', '-no-color'], d3)
    check('unsatisfied required_version: plan does not proceed', rc != 0 and 'Unsupported Terraform Core version' in out, 'rc=%s %s' % (rc, out))
    rc, out = run(['terraform', 'state', 'list'], d3)
    check('unsatisfied required_version: state operation does not proceed', rc != 0, 'rc=%s %s' % (rc, out))

    m = re.match(r'(\d+)\.(\d+)', ver)
    in_range = bool(m) and (1, 10) <= (int(m.group(1)), int(m.group(2))) < (2, 0)
    d4 = os.path.join(root, 'ver_ok')
    os.makedirs(d4)
    with open(os.path.join(d4, 'main.tf'), 'w') as f:
        f.write('terraform {\n  required_version = ">= 1.10, < 2.0"\n}\nresource "terraform_data" "demo" {\n  input = "x"\n}\n')
    run(['terraform', 'init', '-no-color'], d4)
    rc, out = run(['terraform', 'plan', '-no-color'], d4)
    check('required_version ">= 1.10, < 2.0" accepts installed %s (in range: %s)' % (ver, in_range), (rc == 0) == in_range, 'rc=%s %s' % (rc, out))
finally:
    shutil.rmtree(root, ignore_errors=True)

print('failures:', fails)
sys.exit(1 if fails else 0)
