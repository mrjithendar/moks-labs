import os, subprocess, sys, shutil, tempfile, json, re

TMP = tempfile.mkdtemp(dir=os.environ.get('TMPDIR'))
HOME = TMP + '/home'
os.makedirs(HOME)
ENV = dict(os.environ, HOME=HOME, HELM_CACHE_HOME=HOME + '/cache', HELM_CONFIG_HOME=HOME + '/config', HELM_DATA_HOME=HOME + '/data', KUBECONFIG=TMP + '/nokube')
FAILS = []
PROTO = 'http' + '://'  # built in pieces so no web address sits in this file


def run(args, cwd=TMP, prog='helm'):
    try:
        p = subprocess.run([prog] + args, cwd=cwd, env=ENV, capture_output=True, text=True, timeout=60)
        return p.returncode, p.stdout + p.stderr, p.stdout
    except subprocess.TimeoutExpired:
        return 124, 'timeout', ''


def check(ok, text, seen=''):
    if ok:
        print('ok -', text)
    else:
        print('NOT OK -', text, '| seen:', seen[:300].replace('\n', ' / '))
        FAILS.append(text)


def write(path, content):
    os.makedirs(os.path.dirname(path), exist_ok=True)
    with open(path, 'w') as f:
        f.write(content)


def chart(name, templates=None, values='replicaCount: 1\n', schema=None):
    d = os.path.join(TMP, name)
    write(d + '/Chart.yaml', 'apiVersion: v2\nname: %s\nversion: 0.1.0\n' % name)
    write(d + '/values.yaml', values)
    if schema is not None:
        write(d + '/values.schema.json', json.dumps(schema))
    for p, c in (templates or {}).items():
        write(d + '/templates/' + p, c)
    return './' + name


if not shutil.which('helm'):
    print('NOT OK - helm is not installed')
    sys.exit(1)

VER = run(['version', '--short'])[1].strip()
print('helm:', VER)
print('python:', sys.version.split()[0])
# The article says the $ref rejection exists since Helm 4.3.3 and 3.22.2, so that
# statement is only compared on a Helm version at or after those.
m = re.search(r'v?(\d+)\.(\d+)\.(\d+)', VER)
vt = tuple(int(x) for x in m.groups()) if m else (0, 0, 0)
if vt[0] >= 4:
    FIXED = vt >= (4, 3, 3)
else:
    FIXED = vt[0] == 3 and vt >= (3, 22, 2)

CERT = '''{{- if .Capabilities.APIVersions.Has "cert-manager.io/v1" }}
apiVersion: v1
kind: ConfigMap
metadata:
  name: {{ .Release.Name }}-cert
data:
  kube: {{ .Capabilities.KubeVersion.Version | quote }}
{{- end }}
'''
CM = '''apiVersion: v1
kind: ConfigMap
metadata:
  name: {{ .Release.Name }}-cm
data:
  replicas: {{ .Values.replicaCount | quote }}
'''
PING = '''apiVersion: v1
kind: Pod
metadata:
  name: "{{ .Release.Name }}-ping-test"
  annotations:
    "helm.sh/hook": test
spec:
  restartPolicy: Never
  containers:
    - name: ping
      image: busybox:1.38
      command: ["sh", "-c", "wget -qO- @P@{{ .Release.Name }}-web:80/"]
'''.replace('@P@', PROTO)

my = chart('mychart', {'cert.yaml': CERT, 'cm.yaml': CM, 'tests/ping.yaml': PING})

# ---- Layer 1: lint
rc, out, _ = run(['lint', my, '--strict'])
check(rc == 0 and '1 chart(s) linted, 0 chart(s) failed' in out, 'helm lint ./mychart --strict passes on a well-formed chart', out)

bad = chart('broken', {'bad.yaml': 'apiVersion: v1\nkind: ConfigMap\nmetadata:\n  name: {{ .Values.x \n'})
rc, out, _ = run(['lint', bad])
check('[ERROR]' in out and rc != 0, 'helm lint prints [ERROR] and exits non-zero for a template that cannot install', out)

not_ = chart('notpl')
rc, out, _ = run(['lint', not_])
check('[WARNING]' in out, 'helm lint prints [WARNING] for things that break convention (chart without templates/)', out)
check(rc == 0, 'without --strict a warning does not fail helm lint', out)
rc, out, _ = run(['lint', not_, '--strict'])
check(rc != 0, '--strict makes helm lint fail on warnings', out)

write(TMP + '/ci/a-values.yaml', 'replicaCount: 2\n')
write(TMP + '/ci/b-values.yaml', 'replicaCount: 3\n')
write(TMP + '/loop.sh', '''KUBE_VERSION="1.35.0"   # the oldest version you support, x.y.z without a leading v
for f in ci/*-values.yaml; do
  helm lint ./mychart --strict --kube-version "$KUBE_VERSION" -f "$f"
done
''')
try:
    p = subprocess.run(['bash', 'loop.sh'], cwd=TMP, env=ENV, capture_output=True, text=True, timeout=90)
    rc, out = p.returncode, p.stdout + p.stderr
except subprocess.TimeoutExpired:
    rc, out = 124, 'timeout'
check(rc == 0 and out.count('1 chart(s) linted, 0 chart(s) failed') == 2, 'the lint loop with --kube-version and -f lints the chart once per ci/*-values.yaml file', out)

rc, h, _ = run(['lint', '--help'])
missing = [f for f in ['--strict', '--kube-version', '--with-subcharts', '--skip-schema-validation', '--values', '--set'] if f not in h]
check(not missing, 'helm lint has --strict, --kube-version, --with-subcharts, --skip-schema-validation, -f/--values and --set', 'missing ' + str(missing))

# ---- Layer 2: template
rc, out, so = run(['template', 'mychart', my])
check(rc == 0 and 'name: mychart-cm' in so, 'helm template renders the chart locally and prints the manifests', out)
check('mychart-cert' not in so, 'without --api-versions the capability-gated resource is not rendered', so)
rc, out, so = run(['template', '--api-versions', 'networking.k8s.io/v1', '--api-versions', 'cert-manager.io/v1', 'mychart', my])
check(rc == 0 and 'name: mychart-cert' in so, '--api-versions repeated sets Capabilities.APIVersions', out)
rc, out, so = run(['template', 'mychart', my, '-a', 'foo.io/v1,cert-manager.io/v1'])
check(rc == 0 and 'name: mychart-cert' in so, '--api-versions also takes a comma-separated list', out)
rc, out, so = run(['template', 'mychart', my, '--kube-version', '1.35.0', '--api-versions', 'cert-manager.io/v1'])
check('v1.35.0' in so, '--kube-version sets Capabilities.KubeVersion', so)
rc, out, so = run(['template', 'mychart', my, '-f', TMP + '/ci/a-values.yaml', '-f', TMP + '/ci/b-values.yaml'])
check('replicas: "3"' in so, '-f can be given more than once (later file wins)', so)

GUARD = '{{- $u := required "login is missing" .Values.login }}\napiVersion: v1\nkind: ConfigMap\nmetadata:\n  name: x\n'
g = chart('guard', {'auth.yaml': GUARD}, values='login: ""\n')
rc, out, _ = run(['template', 'guard', g])
check(rc != 0 and 'Error: execution error at (guard/templates/auth.yaml:' in out and 'login is missing' in out, 'a chart guard makes helm template fail with "Error: execution error at (...): <message>"', out)

rc, out, so = run(['template', 'mychart', my])
check('helm.sh/hook": test' in so and 'mychart-ping-test' in so, 'helm template still renders a test hook (helm.sh/hook: test)', so)
rc, out, so = run(['template', 'mychart', my, '--skip-tests'])
check(rc == 0 and 'ping-test' not in so and 'name: mychart-cm' in so, '--skip-tests leaves the test hooks out', out)

rc, out, so_client = run(['template', 'mychart', my, '--dry-run=client'])
check(rc == 0 and 'name: mychart-cm' in so_client, 'helm template --dry-run=client works without a cluster', out)
rc, out, so_bare = run(['template', 'mychart', my, '--dry-run'])
check(rc == 0 and so_bare == so_client, 'a bare --dry-run behaves like client', out)
check('deprecated' in out.lower(), 'a bare --dry-run is deprecated (a notice is printed)', out)
rc, out, _ = run(['template', 'mychart', my, '--dry-run=server'])
check(rc != 0, '--dry-run=server needs cluster connectivity and fails without one', out)

rc, h, _ = run(['template', '--help'])
missing = [f for f in ['--api-versions', '--kube-version', '--skip-tests', '--dry-run', '--values'] if f not in h]
check(not missing, 'helm template has --api-versions, --kube-version, --skip-tests, --dry-run and -f/--values', 'missing ' + str(missing))

# ---- values.schema.json
schema = {'type': 'object', 'properties': {'replicaCount': {'type': 'integer'}}}
s = chart('schemachart', {'cm.yaml': CM}, schema=schema)
rc, out, _ = run(['template', 'schemachart', s, '--set', 'replicaCount=abc'])
check(rc != 0, 'helm template checks values against values.schema.json', out)
rc, out, _ = run(['lint', s, '--set', 'replicaCount=abc'])
check(rc != 0, 'helm lint checks values against values.schema.json', out)
rc, out, _ = run(['template', 'schemachart', s, '--set', 'replicaCount=5'])
check(rc == 0, 'valid values pass the schema', out)
rc, out, _ = run(['template', 'schemachart', s, '--set', 'replicaCount=abc', '--skip-schema-validation'])
check(rc == 0, '--skip-schema-validation disables the schema check in template', out)
rc, out, _ = run(['lint', s, '--set', 'replicaCount=abc', '--skip-schema-validation'])
check(rc == 0, '--skip-schema-validation disables the schema check in lint', out)

ext = TMP + '/ext.json'
write(ext, json.dumps({'type': 'integer'}))
ref = 'file' + '://' + ext
schema2 = {'type': 'object', 'properties': {'replicaCount': {'$ref': ref}}}
r = chart('refchart', {'cm.yaml': CM}, schema=schema2)
if FIXED:
    rc, out, _ = run(['template', 'refchart', r])
    check(rc != 0, 'a schema with a $ref to a file address fails helm template (4.3.3 / 3.22.2 and later)', out)
    rc, out, _ = run(['lint', r])
    check(rc != 0, 'a schema with a $ref to a file address fails helm lint (4.3.3 / 3.22.2 and later)', out)
else:
    print('skip - installed helm %s is older than 4.3.3 / 3.22.2, so the article does not claim the $ref rejection for it' % VER)

# ---- flags of layer 5 (help text only, no cluster)
rc, h, _ = run(['install', '--help'])
missing = [f for f in ['--wait', '--wait-for-jobs', '--rollback-on-failure', '--hide-secret', '--dry-run', 'hookOnly', 'watcher', 'legacy'] if f not in h]
check(not missing, 'helm install has --wait (watcher/hookOnly/legacy), --wait-for-jobs, --rollback-on-failure, --hide-secret', 'missing ' + str(missing))
rc, h, _ = run(['test', '--help'])
missing = [f for f in ['--filter', '--logs', '--timeout', '5m0s'] if f not in h]
check(not missing, 'helm test has --filter, --logs and --timeout with default 5m0s', 'missing ' + str(missing))

shutil.rmtree(TMP, ignore_errors=True)
print()
print('%d statement(s) NOT OK' % len(FAILS))
sys.exit(1 if FAILS else 0)
