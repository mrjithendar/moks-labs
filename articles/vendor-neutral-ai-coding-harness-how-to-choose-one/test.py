import os, subprocess, sys, tempfile, pathlib

BASH = r"""mkdir -p skills/review-terraform-plan
cat > skills/review-terraform-plan/SKILL.md <<'EOF'
---
name: review-terraform-plan
description: Review a Terraform plan for destructive changes before apply. Use when the user shares plan output or asks whether an apply is safe.
---

# Review a Terraform plan

1. List every resource marked for destroy or replace.
2. Flag changes to stateful resources first.
3. State whether the plan is safe to apply, and why.
EOF

python3 - <<'EOF'
import pathlib, re, sys
path = pathlib.Path('skills/review-terraform-plan/SKILL.md')
front = path.read_text().split('---')[1]
fields = dict(line.split(': ', 1) for line in front.strip().splitlines())
name, desc = fields.get('name', ''), fields.get('description', '')
problems = []
if len(name) > 64: problems.append('name over 64 characters')
if not re.fullmatch(r'[a-z0-9-]+', name): problems.append('name has characters other than lowercase letters, numbers and hyphens')
if re.search(r'anthropic|claude', name): problems.append('name uses a reserved word')
if name != path.parent.name: problems.append('name does not match the directory name')
if not desc or len(desc) > 1024: problems.append('description empty or over 1024 characters')
if re.search(r'<[^>]+>', name + desc): problems.append('XML tag in name or description')
print('; '.join(problems) if problems else 'ok: ' + name)
sys.exit(1 if problems else 0)
EOF
"""

# The python part of the article's block, extracted verbatim for the negative cases
PY = BASH.split("python3 - <<'EOF'\n")[1].rsplit("EOF\n", 1)[0]

fails = 0
def report(ok, text, seen=''):
    global fails
    if not ok:
        fails += 1
    print(('ok' if ok else 'NOT OK') + ': ' + text + ('' if ok else ' -- saw: ' + seen))

print(sys.version.split()[0], '(python3)')
print(subprocess.run(['bash', '--version'], capture_output=True, text=True).stdout.splitlines()[0])

root = pathlib.Path(tempfile.mkdtemp(dir=os.environ.get('TMPDIR')))

# Positive case: the article's block exactly as written
w = root / 'main'
w.mkdir()
(w / 'step1.sh').write_text(BASH)
r = subprocess.run(['bash', 'step1.sh'], cwd=w, capture_output=True, text=True, timeout=60)
report(r.stdout == 'ok: review-terraform-plan\n', "Step 1 prints exactly 'ok: review-terraform-plan'", repr(r.stdout + r.stderr))
report(r.returncode == 0, 'Step 1 exits with status 0 for the valid skill', str(r.returncode))

# Negative cases: same python check, SKILL.md frontmatter changed.
# The directory stays review-terraform-plan because the script hard-codes that path.
def case(label, name, desc, expect):
    d = root / label
    sd = d / 'skills' / 'review-terraform-plan'
    sd.mkdir(parents=True)
    (sd / 'SKILL.md').write_text('---\nname: %s\ndescription: %s\n---\n\n# body\n' % (name, desc))
    p = subprocess.run(['python3', '-'], input=PY, cwd=d, capture_output=True, text=True, timeout=30)
    out = p.stdout.strip()
    report(expect in out and p.returncode == 1, 'check flags: ' + expect + ' (exit status 1)', repr(out + p.stderr) + ' exit=' + str(p.returncode))

ok_desc = 'Review a plan.'
case('mismatch', 'other-name', ok_desc, 'name does not match the directory name')
case('long', 'a' * 65, ok_desc, 'name over 64 characters')
case('upper', 'Review_Terraform', ok_desc, 'name has characters other than lowercase letters, numbers and hyphens')
case('claude', 'claude-helper', ok_desc, 'name uses a reserved word')
case('anthropic', 'my-anthropic-skill', ok_desc, 'name uses a reserved word')
case('xml', 'review-terraform-plan', 'Review <b>bold</b> plan', 'XML tag in name or description')
case('longdesc', 'review-terraform-plan', 'x' * 1025, 'description empty or over 1024 characters')

# Boundary: exactly 64 chars name and 1024 chars description should not trigger length problems
d = root / 'bound'
sd = d / 'skills' / 'review-terraform-plan'
sd.mkdir(parents=True)
(sd / 'SKILL.md').write_text('---\nname: %s\ndescription: %s\n---\nbody\n' % ('a' * 64, 'x' * 1024))
p = subprocess.run(['python3', '-'], input=PY, cwd=d, capture_output=True, text=True, timeout=30)
report('over 64' not in p.stdout and 'over 1024' not in p.stdout, '64-character name and 1024-character description are not flagged for length', repr(p.stdout))

print('failures:', fails)
sys.exit(1 if fails else 0)
