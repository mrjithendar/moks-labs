import json, os, shutil, subprocess, sys, tempfile

# Everything runs offline: only the built-in terraform_data resource and the local backend are used.
ROOT = tempfile.mkdtemp(prefix='tflab', dir=os.environ.get('TMPDIR'))
ENV = {k: v for k, v in os.environ.items() if not k.startswith('TF_')}
ENV.update(CHECKPOINT_DISABLE='1', TF_IN_AUTOMATION='1', TF_INPUT='0')
bad = []


def check(ok, msg, seen=''):
    print('ok' if ok else 'NOT OK', '-', msg)
    if not ok:
        print('    seen:', ' '.join(str(seen).split())[-500:])
        bad.append(msg)


def n(s):
    for c in '│╷╵':
        s = s.replace(c, ' ')
    return ' '.join(s.split())


def w(d, name, text):
    p = os.path.join(ROOT, d, name)
    os.makedirs(os.path.dirname(p), exist_ok=True)
    with open(p, 'w') as f:
        f.write(text)


def run(d, args, env=None):
    e = dict(ENV)
    e.update(env or {})
    p = subprocess.run(['terraform', '-chdir=' + os.path.join(ROOT, d)] + args, capture_output=True, text=True, env=e, timeout=150)
    return p.returncode, p.stdout, p.stderr


def tf(d, *a, env=None):
    rc, o, e = run(d, list(a), env)
    return rc, o + e


def init(d):
    return tf(d, 'init', '-no-color')


def plan(d, *a, env=None):
    return tf(d, 'plan', '-no-color', '-input=false', *a, env=env)


def apply(d, *a, env=None):
    return tf(d, 'apply', '-no-color', '-input=false', '-auto-approve', *a, env=env)


def outraw(d, name):
    return run(d, ['output', '-raw', name])[1]


def outjson(d):
    return json.loads(run(d, ['output', '-json'])[1])


def var(name, typ, default=None, extra=''):
    s = 'variable "%s" {\n  type = %s\n' % (name, typ)
    if default is not None:
        s += '  default = %s\n' % default
    return s + extra + '}\n'


print(subprocess.run(['terraform', 'version'], capture_output=True, text=True, env=ENV).stdout.strip())

# ---------- hands-on practice: first two files
VERS = '''terraform {
  required_version = ">= 1.10, < 2.0"
}
'''
w('practice', 'versions.tf', VERS)
w('practice', 'main.tf', '''resource "terraform_data" "site" {
  input = {
    name = "practice-site"
  }
}
''')
rc, o = init('practice')
check(rc == 0, 'terraform init works with only the built-in terraform_data (no provider download)', o)
rc, o = plan('practice')
check(rc == 0 and 'Plan: 1 to add' in o, 'init + plan of the two starter files shows Plan: 1 to add', o)
rc, o = apply('practice')
check(rc == 0 and os.path.exists(os.path.join(ROOT, 'practice', 'terraform.tfstate')), 'apply only writes a local state file', o)
rc, o = plan('practice')
check(rc == 0 and 'No changes' in o, 'a second run does nothing (declarative)', o)

# ---------- suggested answers (copied from the article)
D = 'answers'
w(D, 'versions.tf', VERS)
w(D, 'variables.tf', '''variable "environment" {
  description = "Short environment name used in every label."
  type        = string
  default     = "dev"

  validation {
    condition     = can(regex("^[a-z][a-z0-9-]{0,19}$", var.environment))
    error_message = "Use a lowercase environment name, up to 20 characters."
  }
}

variable "services" {
  description = "Service names. Each one becomes a stable key."
  type        = list(string)
  default     = ["web", "cart"]
}
''')
w(D, 'locals.tf', '''locals {
  name_prefix = "practice-${var.environment}"
  common_tags = {
    Environment = var.environment
    ManagedBy   = "Terraform"
  }
}
''')
w(D, 'main.tf', '''resource "terraform_data" "site" {
  input = {
    name = "${local.name_prefix}-site"
    tags = local.common_tags
  }
}

module "labels" {
  source = "./modules/labels"

  prefix   = local.name_prefix
  services = var.services
  tags     = local.common_tags
}
''')
w(D, 'outputs.tf', '''output "site_name" {
  description = "Name recorded by the practice resource."
  value       = terraform_data.site.output.name
}

output "service_labels" {
  description = "One label per service, keyed by service name."
  value       = module.labels.labels
}
''')
w(D, 'modules/labels/main.tf', '''variable "prefix" {
  type = string
}

variable "services" {
  type = list(string)
}

variable "tags" {
  type    = map(string)
  default = {}
}

resource "terraform_data" "label" {
  for_each = toset(var.services)

  input = {
    name = "${var.prefix}-${each.key}"
    tags = merge(var.tags, { Service = each.key })
  }
}

output "labels" {
  value = { for name, label in terraform_data.label : name => label.output.name }
}
''')
rc, o = tf(D, 'fmt', '-check', '-no-color', '-recursive')
check(rc == 0, 'terraform fmt -check passes on the suggested answers', o)
rc, o = tf(D, 'validate', '-no-color')
check(rc != 0 and 'Module not installed' in n(o), 'the module is not usable until terraform init is run again', o)
init(D)
rc, o = tf(D, 'validate', '-no-color')
check(rc == 0, 'validate succeeds after init', o)
rc, o = plan(D)
check(rc == 0 and 'Plan: 3 to add' in o, 'plan of the suggested answers shows 3 to add', o)
p = n(o)
sec = p.split('Changes to Outputs:')[-1]
sl = sec.split('service_labels', 1)[1] if 'service_labels' in sec else ''
# the map keys are known, only the label values are unknown, so look for the marker inside the service_labels part
check('site_name = (known after apply)' in sec and '(known after apply)' in sl, 'both outputs show (known after apply) in the plan', p[-600:])
rc, o = plan(D, '-var', 'environment=Prod')
check(rc != 0 and 'Invalid value for variable' in n(o) and 'Use a lowercase environment name, up to 20 characters.' in n(o), 'plan -var environment=Prod stops with Invalid value for variable and the message', o)
for val, ok in [('qa', True), ('qa-1', True), ('1abc', False), ('a' * 20, True), ('a' * 21, False), ('a_b', False)]:
    rc, o = plan(D, '-var', 'environment=' + val)
    check((rc == 0) == ok, 'environment=%s is %s by the validation' % (val, 'accepted' if ok else 'rejected'), o)
rc, o = apply(D)
st = run(D, ['state', 'list'])[1].split()
check(rc == 0 and 'terraform_data.site' in st and 'module.labels.terraform_data.label["web"]' in st and 'module.labels.terraform_data.label["cart"]' in st, 'for_each instances are addressed by key, e.g. label["web"]', st)
check(outraw(D, 'site_name') == 'practice-dev-site', 'site_name output is practice-dev-site after apply', outraw(D, 'site_name'))
check(outjson(D)['service_labels']['value'] == {'cart': 'practice-dev-cart', 'web': 'practice-dev-web'}, 'service_labels maps service name to label', outjson(D))
rc, o = plan(D)
check(rc == 0 and 'No changes' in o, 'second run of the answers changes nothing', o)
rc, o = plan(D, '-var', 'services=["cart","web"]')
check(rc == 0 and 'No changes' in o, 'reordering a for_each list shows no changes', o)
rc, o = plan(D, '-var', 'services=["cart"]')
check(rc == 0 and '0 to add, 0 to change, 1 to destroy' in o and 'label["web"] will be destroyed' in n(o), 'removing a name deletes only that instance', o)

# ---------- repository-style variables, tfvars in a subfolder, precondition
D = 'repo'
w(D, '_variables.tf', '''variable "environment" {
  type = string
  validation {
    condition     = can(regex("^[a-z][a-z0-9-]{0,19}$", var.environment))
    error_message = "Use a lowercase environment name, up to 20 characters."
  }
}

variable "availability_zones" {
  description = "Two or three distinct standard AZs in aws_region, in stable order. Changing order replaces subnets."
  type        = list(string)
  validation {
    condition     = length(var.availability_zones) >= 2 && length(var.availability_zones) <= 3 && length(distinct(var.availability_zones)) == length(var.availability_zones)
    error_message = "Specify two or three distinct availability zones."
  }
}

variable "single_nat_gateway" {
  description = "Cost-saving demo option. True routes all private subnets via the first AZ and loses AZ-level egress redundancy."
  type        = bool
  default     = false
}

variable "userid" {
  type = string
}

variable "aws_region" {
  type = string
}

variable "vpc_cidr" {
  type = string
}
''')
# stand-in for the data source: a fixed list of zones, with the article's precondition
w(D, 'main.tf', '''locals {
  zones = ["us-east-1a", "us-east-1b", "us-east-1c"]
}

resource "terraform_data" "vpc" {
  input = var.vpc_cidr
  lifecycle {
    precondition {
      condition     = alltrue([for az in var.availability_zones : contains(local.zones, az)])
      error_message = "All selected AZs must be available standard zones in aws_region."
    }
  }
}

output "environment" {
  value = var.environment
}
''')
# placeholder address range replaced by a real one
w(D, 'vars/terraform.tfvars', '''environment        = "demo"
userid             = "owner-tag"
aws_region         = "us-east-1"
vpc_cidr           = "10.0.0.0/16"
availability_zones = ["us-east-1a", "us-east-1b"]
# False = one NAT per AZ. True reduces demo costs but makes egress depend on one AZ.
single_nat_gateway = false
''')
init(D)
rc, o = plan(D)
check(rc != 0 and 'No value for required variable' in n(o), 'vars/terraform.tfvars in a subfolder is not loaded automatically: required variables are missing', o)
rc, o = plan(D, '-var-file=vars/terraform.tfvars')
check(rc == 0 and 'Plan: 1 to add' in o, 'with -var-file=vars/terraform.tfvars the plan works', o)
apply(D, '-var-file=vars/terraform.tfvars')
check(outraw(D, 'environment') == 'demo', 'the tfvars value is used', outraw(D, 'environment'))
VF = '-var-file=vars/terraform.tfvars'
rc, o = plan(D, VF, '-var', 'environment=Demo')
check(rc != 0 and 'Use a lowercase environment name, up to 20 characters.' in n(o), 'environment validation rejects Demo', o)
for azs, ok, why in [('["us-east-1a"]', False, 'one zone'), ('["us-east-1a","us-east-1a"]', False, 'duplicate zones'), ('["us-east-1a","us-east-1b","us-east-1c","us-east-1d"]', False, 'four zones'), ('["us-east-1a","us-east-1b","us-east-1c"]', True, 'three zones')]:
    rc, o = plan(D, VF, '-var', 'availability_zones=' + azs)
    good = (rc == 0) if ok else (rc != 0 and 'Specify two or three distinct availability zones.' in n(o))
    check(good, 'availability_zones validation: %s %s' % (why, 'accepted' if ok else 'rejected with the message'), o)
rc, o = plan(D, VF, '-var', 'availability_zones=["us-west-2a","us-east-1b"]')
check(rc != 0 and 'All selected AZs must be available standard zones in aws_region.' in n(o), 'a lifecycle precondition stops the plan for an unavailable zone', o)

# ---------- where values come from, and which wins
D = 'prec'
w(D, 'main.tf', var('environment', 'string', '"dflt"') + 'output "environment" {\n  value = var.environment\n}\n')
w(D, 'sub/bad.tf', 'this is not valid HCL at all {{{\n')
init(D)
rc, o = tf(D, 'validate', '-no-color')
check(rc == 0, 'a broken .tf file in a subfolder is never read', o)
apply(D)
check(outraw(D, 'environment') == 'dflt', 'the default is used when nothing else is set', outraw(D, 'environment'))
apply(D, env={'TF_VAR_environment': 'envv'})
check(outraw(D, 'environment') == 'envv', 'TF_VAR_environment overrides the default', outraw(D, 'environment'))
w(D, 'terraform.tfvars', 'environment = "filev"\n')
apply(D, env={'TF_VAR_environment': 'envv'})
check(outraw(D, 'environment') == 'filev', 'terraform.tfvars overrides TF_VAR_', outraw(D, 'environment'))
apply(D, '-var', 'environment=clv', env={'TF_VAR_environment': 'envv'})
check(outraw(D, 'environment') == 'clv', '-var overrides terraform.tfvars', outraw(D, 'environment'))
w(D, 'a.auto.tfvars', 'environment = "autov"\n')
apply(D)
check(outraw(D, 'environment') == 'autov', '*.auto.tfvars overrides terraform.tfvars', outraw(D, 'environment'))
w(D, 'vars/x.tfvars', 'environment = "xv"\n')
apply(D, '-var-file=vars/x.tfvars')
check(outraw(D, 'environment') == 'xv', '-var-file overrides *.auto.tfvars', outraw(D, 'environment'))
os.remove(os.path.join(ROOT, D, 'terraform.tfvars'))
os.remove(os.path.join(ROOT, D, 'a.auto.tfvars'))
w(D, 'vars/terraform.tfvars', 'environment = "subv"\n')
apply(D, env={'environment': 'shellv'})
check(outraw(D, 'environment') == 'dflt', 'a plain shell variable environment=... and vars/terraform.tfvars do nothing', outraw(D, 'environment'))

# ---------- expressions
D = 'expr'
w(D, 'variables.tf', var('environment', 'string', '"demo"') + var('userid', 'string', '""') + var('tags', 'map(string)', '{}') + var('single_nat_gateway', 'bool', 'false') + var('availability_zones', 'list(string)', '["us-east-1a", "us-east-1b"]') + var('vpc_cidr', 'string', '"10.0.0.0/16"') + var('ses_enabled', 'bool', 'false'))
# the two subnet-splat lines of the article's locals block are left out: they need aws_subnet resources
w(D, 'main.tf', '''locals {
  common_tags = merge(var.tags, {
    Project     = "roboshop-ai"
    Environment = var.environment
    ManagedBy   = "Terraform"
  }, var.userid != "" ? { Owner = var.userid } : {})
  name_prefix = "roboshop"
  nat_count   = var.single_nat_gateway ? 1 : length(var.availability_zones)
  vpc_tags = merge(local.common_tags, {
    Name = "${local.name_prefix}-vpc-${var.environment}"
  })
}

resource "terraform_data" "ses" {
  count = var.ses_enabled ? 1 : 0
}

output "vpc_tags" {
  value = local.vpc_tags
}

output "nat_count" {
  value = local.nat_count
}

output "private_cidrs" {
  value = [for i in range(2) : cidrsubnet(var.vpc_cidr, 4, i)]
}

output "public_cidrs" {
  value = [for i in range(2) : cidrsubnet(var.vpc_cidr, 8, 240 + i)]
}
''')
init(D)
rc, o = apply(D)
o = outjson(D)
check(o['vpc_tags']['value']['Name'] == 'roboshop-vpc-demo', 'the Name tag becomes roboshop-vpc-demo', o['vpc_tags'])
check(o['vpc_tags']['value'].get('Environment') == 'demo' and o['vpc_tags']['value'].get('ManagedBy') == 'Terraform' and 'Owner' not in o['vpc_tags']['value'], 'common_tags has the standard tags and no Owner when userid is empty', o['vpc_tags'])
check(o['private_cidrs']['value'] == ['10.0.0.0/20', '10.0.16.0/20'], 'cidrsubnet(/16, 4, i) gives 10.0.0.0/20 then 10.0.16.0/20', o['private_cidrs'])
check(o['public_cidrs']['value'][0] == '10.0.240.0/24', 'cidrsubnet(/16, 8, 240) gives 10.0.240.0/24', o['public_cidrs'])
check(o['nat_count']['value'] == 2, 'nat_count is the number of zones when single_nat_gateway is false', o['nat_count'])
apply(D, '-var', 'userid=me', '-var', 'single_nat_gateway=true')
o = outjson(D)
check(o['vpc_tags']['value'].get('Owner') == 'me' and o['nat_count']['value'] == 1, 'Owner appears only when userid is set; single_nat_gateway gives nat_count 1', o)
rc, o = plan(D)
check('No changes' in o or 'Changes to Outputs' in o, 'count = 0 creates nothing for the optional resource', o)
rc, o = plan(D, '-var', 'ses_enabled=true')
check(rc == 0 and 'Plan: 1 to add' in o, 'count = var.flag ? 1 : 0 switches a resource on', o)

# ---------- count replaces by position
# terraform_data marks replacement by its triggers_replace argument with 'must be replaced' but prints no '# forces replacement'
# note (that marker belongs to provider schemas such as the article's aws_subnet), so it is not demanded here.
D = 'rep'
w(D, 'main.tf', var('azs', 'list(string)', '["a", "b"]') + 'resource "terraform_data" "sub" {\n  count            = length(var.azs)\n  triggers_replace = var.azs[count.index]\n}\n')
init(D)
apply(D)
rc, o = plan(D, '-var', 'azs=["b","a"]')
check(rc == 0 and '-/+' in o and 'must be replaced' in o and '2 to add, 0 to change, 2 to destroy' in o and '(known after apply)' in o, 'reordering a count list replaces the instances: -/+, must be replaced, known after apply', o)

# ---------- moved and removed
D = 'mv'
w(D, 'main.tf', 'resource "terraform_data" "pl_rt" {\n  input = "x"\n}\n')
init(D)
apply(D)
w(D, 'main.tf', 'resource "terraform_data" "public" {\n  input = "x"\n}\n')
rc, o = plan(D)
check('1 to add, 0 to change, 1 to destroy' in o, 'a rename without a moved block looks like destroy and create', o)
w(D, 'main.tf', '''resource "terraform_data" "public" {
  input = "x"
}

moved {
  from = terraform_data.pl_rt
  to   = terraform_data.public
}
''')
rc, o = plan(D)
check(rc == 0 and 'has moved' in n(o) and '0 to add, 0 to change, 0 to destroy' in o, 'with a moved block the plan says has moved, with no replacement', o)
apply(D)
w(D, 'main.tf', '''removed {
  from = terraform_data.public
  lifecycle {
    destroy = false
  }
}
''')
rc, o = plan(D)
check(rc == 0 and 'no longer be managed' in n(o), 'a removed block with destroy = false plans to forget the object', o)
apply(D)
rc, o = tf(D, 'state', 'list')
check(rc == 0 and o.strip() == '', 'after apply the object is gone from state', o)

# ---------- stale saved plan
D = 'stale'
w(D, 'main.tf', var('x', 'string', '"1"') + 'resource "terraform_data" "a" {\n  input = var.x\n}\n')
init(D)
apply(D)
plan(D, '-out=p1.tfplan', '-var', 'x=2')
apply(D, '-var', 'x=3')
rc, o = tf(D, 'apply', '-no-color', '-input=false', 'p1.tfplan')
check(rc != 0 and 'stale' in o.lower(), 'apply of a saved plan is refused once the state has changed', o)

# ---------- sensitive values
D = 'sens'
w(D, 'main.tf', var('secret', 'string', '"hunter2"', '  sensitive = true\n') + 'resource "terraform_data" "s" {\n  input = var.secret\n}\n\noutput "pw" {\n  value     = var.secret\n  sensitive = true\n}\n')
init(D)
apply(D)
rc, o, e = run(D, ['output'])
check('<sensitive>' in o and 'hunter2' not in o, 'terraform output hides a sensitive output', o)
check('hunter2' in run(D, ['output', '-json'])[1], 'output -json prints the sensitive value', '')
check(outraw(D, 'pw') == 'hunter2', 'output -raw prints the sensitive value', '')
with open(os.path.join(ROOT, D, 'terraform.tfstate')) as f:
    check('hunter2' in f.read(), 'sensitive values are still stored in state', '')

shutil.rmtree(ROOT, ignore_errors=True)
print('FAILED: %d' % len(bad) if bad else 'all checks passed')
sys.exit(1 if bad else 0)
