import json, os, subprocess, sys, tempfile

fails = 0


def check(ok, what, seen=None):
    global fails
    if ok:
        print('ok', what)
    else:
        fails += 1
        print('NOT OK', what, '| seen:', repr(seen))


for cmd in (['jq', '--version'], ['bash', '--version']):
    out = subprocess.run(cmd, capture_output=True, text=True).stdout.splitlines()
    print(out[0] if out else cmd[0])

# Made-up output of: kubectl get validatingadmissionpolicies -o json
data = {'items': [
    {'metadata': {'name': 'p-explicit-fail'}, 'spec': {'failurePolicy': 'Fail', 'paramKind': {'kind': 'K8sFoo'}}},
    {'metadata': {'name': 'p-default'}, 'spec': {'paramKind': {'kind': 'K8sBar'}}},
    {'metadata': {'name': 'p-ignore'}, 'spec': {'failurePolicy': 'Ignore', 'paramKind': {'kind': 'K8sBaz'}}},
    {'metadata': {'name': 'p-noparam'}, 'spec': {'failurePolicy': 'Fail'}},
    {'metadata': {'name': 'p-nullparam'}, 'spec': {'paramKind': None}},
    {'metadata': {'name': 'p-ignore-noparam'}, 'spec': {'failurePolicy': 'Ignore'}},
]}

# The article's jq program, copied as is; the JSON comes from stdin instead of kubectl.
prog = '''
  .items[]
  | select((.spec.failurePolicy // "Fail") == "Fail" and .spec.paramKind != null)
  | "\\(.metadata.name)  params: \\(.spec.paramKind.kind)"'''
r = subprocess.run(['jq', '-r', prog], input=json.dumps(data), capture_output=True, text=True, timeout=30)
print('jq rc', r.returncode, r.stderr.strip())
lines = r.stdout.splitlines()
check('p-explicit-fail  params: K8sFoo' in lines, 'explicit Fail policy with paramKind is listed as "name  params: Kind"', lines)
check('p-default  params: K8sBar' in lines, 'policy with no failurePolicy (default Fail) and paramKind is listed', lines)
check(not any('p-ignore' in l for l in lines), 'Ignore policies are not listed', lines)
check(not any('p-noparam' in l for l in lines), 'Fail policy without paramKind is not listed', lines)
check(not any('p-nullparam' in l for l in lines), 'policy with paramKind null is not listed', lines)
check(lines == ['p-explicit-fail  params: K8sFoo', 'p-default  params: K8sBar'], 'exactly the two expected lines are printed', lines)

# The article's mkdir/printf, with /etc/rancher/k3s replaced by a temp folder (no root here).
# The service restart line is left out: no service exists here.
base = tempfile.mkdtemp(dir=os.environ.get('TMPDIR'))
script = r'''set -e
mkdir -p "$BASE/config.yaml.d"
printf 'kube-apiserver-arg+:\n  - disable-admission-plugins=ValidatingAdmissionPolicy\n' \
  > "$BASE/config.yaml.d/90-no-vap.yaml"
'''
r = subprocess.run(['bash', '-c', script], env=dict(os.environ, BASE=base), capture_output=True, text=True, timeout=30)
path = os.path.join(base, 'config.yaml.d', '90-no-vap.yaml')
check(r.returncode == 0 and os.path.isfile(path), 'mkdir and printf create 90-no-vap.yaml in config.yaml.d', r.stderr)
txt = open(path).read() if os.path.isfile(path) else ''
check(txt == 'kube-apiserver-arg+:\n  - disable-admission-plugins=ValidatingAdmissionPolicy\n',
      'file holds key kube-apiserver-arg+ with one list item disable-admission-plugins=ValidatingAdmissionPolicy', txt)
l = txt.splitlines()
check(len(l) == 2 and l[0].endswith(':') and l[1].startswith('  - '), 'file is a two-line YAML list (key line, indented dash item)', l)

sys.exit(1 if fails else 0)
