import os, subprocess, tempfile, json, tarfile, datetime

fails = 0

def check(name, cond, seen=""):
    global fails
    if cond:
        print("ok", name)
    else:
        fails += 1
        print("NOT OK", name, "| seen:", repr(seen))

def sh(cmd, **kw):
    return subprocess.run(cmd, capture_output=True, text=True, timeout=30, **kw)

for c in (['bash', '--version'], ['jq', '--version'], ['yq', '--version'], ['tar', '--version']):
    try:
        print(sh(c).stdout.splitlines()[0])
    except Exception as e:
        print(c[0], 'version unknown', e)

tmp = tempfile.mkdtemp(dir=os.environ.get('TMPDIR', '/tmp'))

# 1. jq filter from the article, fed made-up policy list instead of kubectl output
flt = '''
  .items[]
  | select((.spec.failurePolicy // "Fail") == "Fail" and .spec.paramKind != null)
  | "\\(.metadata.name)  params: \\(.spec.paramKind.kind)"'''
items = {"items": [
    {"metadata": {"name": "pol-a"}, "spec": {"failurePolicy": "Fail", "paramKind": {"kind": "KindA"}}},
    {"metadata": {"name": "pol-b"}, "spec": {"paramKind": {"kind": "KindB"}}},
    {"metadata": {"name": "pol-c"}, "spec": {"failurePolicy": "Ignore", "paramKind": {"kind": "KindC"}}},
    {"metadata": {"name": "pol-d"}, "spec": {"failurePolicy": "Fail"}},
    {"metadata": {"name": "pol-e"}, "spec": {}},
]}
r = sh(['jq', '-r', flt], input=json.dumps(items))
lines = r.stdout.splitlines()
check("jq filter runs without error", r.returncode == 0, r.stderr)
check("explicit Fail + paramKind is listed as 'name  params: Kind'", "pol-a  params: KindA" in lines, lines)
check("missing failurePolicy counts as Fail and is listed", "pol-b  params: KindB" in lines, lines)
check("failurePolicy Ignore is not listed", not any(l.startswith("pol-c") for l in lines), lines)
check("policy without paramKind is not listed", not any(l.startswith(("pol-d", "pol-e")) for l in lines), lines)
check("exactly two policies listed", len(lines) == 2, lines)

# 2. printf command; path /etc/rancher/k3s moved into a temp folder (no root here), sudo/systemctl left out
cfgdir = os.path.join(tmp, 'etc-rancher-k3s')
script = '''mkdir -p CFG/config.yaml.d
printf 'kube-apiserver-arg+:\\n  - disable-admission-plugins=ValidatingAdmissionPolicy\\n' \\
  > CFG/config.yaml.d/90-no-vap.yaml
'''.replace('CFG', cfgdir)
r = sh(['bash', '-c', script])
f = os.path.join(cfgdir, 'config.yaml.d', '90-no-vap.yaml')
check("printf command creates the 90-no-vap.yaml file", r.returncode == 0 and os.path.exists(f), r.stderr)
if os.path.exists(f):
    txt = open(f).read()
    check("file has the expected two lines of YAML", txt == "kube-apiserver-arg+:\n  - disable-admission-plugins=ValidatingAdmissionPolicy\n", txt)
    y = sh(['yq', '.["kube-apiserver-arg+"][0]', f])
    check("yq reads the first list item as disable-admission-plugins=ValidatingAdmissionPolicy",
          y.stdout.strip().strip('"') == "disable-admission-plugins=ValidatingAdmissionPolicy", y.stdout + y.stderr)
    y = sh(['yq', '.["kube-apiserver-arg+"] | length', f])
    check("the list has exactly one entry", y.stdout.strip() == "1", y.stdout + y.stderr)

# 3. tar backup command, with a fake server folder in place of /var/lib/rancher/k3s/server
srv = os.path.join(tmp, 'server')
os.makedirs(os.path.join(srv, 'db'))
open(os.path.join(srv, 'db', 'state.db'), 'w').write('fake')
open(os.path.join(srv, 'token'), 'w').write('fake-token')
work = os.path.join(tmp, 'work')
os.makedirs(work)
script = '''tar -czf k3s-backup-$(date +%F).tar.gz \\
  -C SRV db token
'''.replace('SRV', srv)
r = sh(['bash', '-c', script], cwd=work)
name = 'k3s-backup-%s.tar.gz' % datetime.date.today().isoformat()
check("tar command makes k3s-backup-<date>.tar.gz", r.returncode == 0 and os.path.exists(os.path.join(work, name)), os.listdir(work))
if os.path.exists(os.path.join(work, name)):
    names = tarfile.open(os.path.join(work, name)).getnames()
    check("archive holds the db folder with state.db and the token", 'db/state.db' in names and 'token' in names, names)

# 4. grep -c fatal count
r = sh(['bash', '-c', "grep -c 'level=fatal'"], input="level=info msg=a\nlevel=fatal msg=b\nlevel=fatal msg=c\n")
check("grep -c counts two fatal lines", r.stdout.strip() == "2", r.stdout)
r = sh(['bash', '-c', "grep -c 'level=fatal'"], input="level=info msg=a\nlevel=warn msg=b\n")
check("grep -c prints 0 when there are no fatal lines", r.stdout.strip() == "0", r.stdout)

# 5. Gatekeeper values snippet
g = os.path.join(tmp, 'values.yaml')
open(g, 'w').write('defaultCreateVAPForTemplates: false\ndefaultCreateVAPBindingForConstraints: false\n')
for k in ('defaultCreateVAPForTemplates', 'defaultCreateVAPBindingForConstraints'):
    y = sh(['yq', '.' + k, g])
    check("Gatekeeper value %s parses as false" % k, y.stdout.strip() == 'false', y.stdout + y.stderr)

print("failures:", fails)
raise SystemExit(1 if fails else 0)
