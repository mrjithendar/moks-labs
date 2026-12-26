import os, subprocess, json, tempfile, sys, datetime

BASE = tempfile.mkdtemp(dir=os.environ.get('TMPDIR'))
fails = 0


def check(ok, desc, detail=''):
    global fails
    if not ok:
        fails += 1
    print(('ok     ' if ok else 'NOT OK ') + desc + ('' if ok or not detail else '  -> saw: ' + detail))


def write(path, text, mode=None):
    os.makedirs(os.path.dirname(path), exist_ok=True)
    with open(path, 'w') as f:
        f.write(text)
    if mode:
        os.chmod(path, mode)


def run(cmd, env=None, timeout=60):
    e = dict(os.environ)
    e.update(env or {})
    return subprocess.run(cmd, capture_output=True, text=True, env=e, timeout=timeout)


def version(cmd):
    try:
        r = run(cmd)
        return (r.stdout or r.stderr).strip().splitlines()[0]
    except Exception as ex:
        return 'unknown (%s)' % ex


print('bash:', version(['bash', '--version']))
print('jq:', version(['jq', '--version']))
print('yq:', version(['yq', '--version']))
print('python:', sys.version.split()[0])

# ---------- 1. jq filter ----------
FILTER = r'''([$c[0].containers[]? | .imageRef, .image.image | strings] | map({(.): true}) | add // {}) as $used
| [$i[0].images[]?
   | select((.pinned // false) | not)
   | select(any(([.id] + (.repoTags // []) + (.repoDigests // []))[]; $used[.] == true) | not)
   | {name: ((.repoTags // [])[0] // (.repoDigests // [])[0] // .id), size: ((.size // "0") | tonumber)}]
| sort_by(-.size)
'''
d = os.path.join(BASE, 'jq')
write(d + '/f.jq', FILTER)
images = {'images': [
    {'id': 'sha256:aaa', 'repoTags': ['app:1'], 'size': '100'},
    {'id': 'sha256:bbb', 'repoTags': ['app:old'], 'size': '500'},
    {'id': 'sha256:ccc', 'repoTags': [], 'repoDigests': ['reg/x@sha256:ccc'], 'size': '900'},
    {'id': 'sha256:ddd', 'size': '50'},
    {'id': 'sha256:eee', 'repoTags': ['pause:3'], 'size': '700', 'pinned': True},
    {'id': 'sha256:fff', 'repoTags': ['web:2'], 'size': '300'},
    {'id': 'sha256:ggg', 'repoTags': [], 'repoDigests': ['reg/y@sha256:ggg'], 'size': '20'},
]}
containers = {'containers': [
    {'imageRef': 'sha256:aaa', 'image': {'image': 'sha256:aaa'}, 'state': 'CONTAINER_EXITED'},
    {'image': {'image': 'web:2'}, 'state': 'CONTAINER_RUNNING'},
    {'image': {'image': 'reg/y@sha256:ggg'}, 'state': 'CONTAINER_EXITED'},
]}
write(d + '/i.json', json.dumps(images))
write(d + '/c.json', json.dumps(containers))
write(d + '/c0.json', json.dumps({}))


def jqrun(cfile):
    return run(['jq', '-c', '--slurpfile', 'c', d + '/' + cfile, '--slurpfile', 'i', d + '/i.json', '-n', '-f', d + '/f.jq'])


r = jqrun('c.json')
try:
    got = json.loads(r.stdout)
except Exception:
    got = r.stdout + r.stderr
exp = [{'name': 'reg/x@sha256:ccc', 'size': 900}, {'name': 'app:old', 'size': 500}, {'name': 'sha256:ddd', 'size': 50}]
check(got == exp, 'jq filter: only unused images, used-by-exited/running containers and pinned skipped, sorted by size desc, name falls back tag->digest->id, size is a number', str(got))
r = jqrun('c0.json')
try:
    got = json.loads(r.stdout)
except Exception:
    got = r.stdout + r.stderr
check(isinstance(got, list) and len(got) == 6 and 'pause:3' not in [x['name'] for x in got],
      'jq filter: with no containers every non-pinned image is listed (pinned pause image still skipped)', str(got))

# ---------- 2. node prune script ----------
PRUNE = r'''# crictl's default 2s deadline is too short for many removals at once (DeadlineExceeded while containerd carries
# on), so allow 10 minutes, and go round once more for anything that still failed.
prune() { k3s crictl --timeout 10m rmi --prune 2>&1; }
out=$(prune)
removed=$(grep -c '^Deleted' <<<"$out")
if grep -v '^Deleted' <<<"$out" | grep -q .; then
  out=$(prune)
  removed=$((removed + $(grep -c '^Deleted' <<<"$out")))
fi
journalctl --vacuum-size=200M >/dev/null 2>&1 || echo 'error journalctl --vacuum-size=200M failed'
apt-get clean || echo 'error apt-get clean failed'
echo "removed=$removed"
'''
FAKE_LOGGER = '#!/bin/bash\necho "$*" >> "$DIR/%s.log"\n%s\n'


def lines(p):
    return open(p).read().splitlines() if os.path.exists(p) else []


def scenario(name, outs, jfail=0, afail=0):
    sd = os.path.join(BASE, name)
    write(sd + '/bin/k3s', '#!/bin/bash\necho "$*" >> "$DIR/k3s.log"\nn=$(wc -l < "$DIR/k3s.log")\n[ -f "$DIR/out$n" ] && cat "$DIR/out$n"\nexit 0\n', 0o755)
    write(sd + '/bin/journalctl', FAKE_LOGGER % ('journalctl', 'exit %d' % jfail), 0o755)
    write(sd + '/bin/apt-get', FAKE_LOGGER % ('apt', 'exit %d' % afail), 0o755)
    for n, o in enumerate(outs, 1):
        write(sd + '/out%d' % n, o)
    write(sd + '/node.sh', PRUNE)
    r = run(['bash', sd + '/node.sh'], env={'DIR': sd, 'PATH': sd + '/bin:' + os.environ['PATH']})
    return r.stdout, lines(sd + '/k3s.log'), lines(sd + '/journalctl.log'), lines(sd + '/apt.log')


out, k3s, jl, al = scenario('s1', ['Deleted: img1\nDeleted: img2\nDeleted: img3\n'])
check(k3s == ['crictl --timeout 10m rmi --prune'], 'prune runs once as "k3s crictl --timeout 10m rmi --prune" when every line is Deleted', str(k3s))
check('removed=3' in out, 'removed counts the three Deleted lines', out)
check(jl == ['--vacuum-size=200M'] and al == ['clean'], 'journalctl --vacuum-size=200M and apt-get clean are called', str(jl) + str(al))
check('error' not in out, 'no error line printed when journalctl and apt-get succeed', out)

out, k3s, jl, al = scenario('s2', ['Deleted: a\nDeleted: b\nE0101 rpc error: code = DeadlineExceeded desc = context deadline exceeded\n', 'Deleted: c\n'])
check(len(k3s) == 2, 'a non-Deleted line in the first pass triggers a second prune', str(k3s))
check('removed=3' in out, 'removed adds the Deleted lines of both passes (2+1=3)', out)

out, k3s, jl, al = scenario('s3', [''])
check(len(k3s) == 1 and 'removed=0' in out, 'nothing to prune: one pass, removed=0', out + str(k3s))

out, k3s, jl, al = scenario('s4', ['Deleted: a\n'], jfail=1, afail=1)
check('error journalctl --vacuum-size=200M failed' in out, 'failing journalctl prints "error journalctl --vacuum-size=200M failed"', out)
check('error apt-get clean failed' in out, 'failing apt-get prints "error apt-get clean failed"', out)

# ---------- 3. masking pipeline ----------
MASK = r'''# Mask every node address before the script prints them.
KUBECONFIG="$RUNNER_TEMP/kubeconfig" kubectl --request-timeout=20s get nodes -o json \
  | jq -r '.items[].status.addresses[] | select(.type | endswith("IP")) | .address' \
  | while IFS= read -r ip; do echo "::add-mask::$ip"; done
'''
md = os.path.join(BASE, 'mask')
nodes = {'items': [
    {'status': {'addresses': [{'type': 'InternalIP', 'address': '10.0.0.5'}, {'type': 'ExternalIP', 'address': '203.0.113.10'}, {'type': 'Hostname', 'address': 'node-one'}]}},
    {'status': {'addresses': [{'type': 'InternalIP', 'address': '10.0.0.6'}, {'type': 'Hostname', 'address': 'node-two'}]}},
]}
write(md + '/nodes.json', json.dumps(nodes))
write(md + '/bin/kubectl', '#!/bin/bash\necho "$KUBECONFIG|$*" >> "$DIR/kubectl.log"\ncat "$DIR/nodes.json"\n', 0o755)
write(md + '/mask.sh', MASK)
r = run(['bash', md + '/mask.sh'], env={'DIR': md, 'RUNNER_TEMP': md + '/rt', 'PATH': md + '/bin:' + os.environ['PATH']})
expm = ['::add-mask::10.0.0.5', '::add-mask::203.0.113.10', '::add-mask::10.0.0.6']
check(r.stdout.splitlines() == expm, 'every ExternalIP/InternalIP gets an ::add-mask:: line, Hostname entries do not', r.stdout + r.stderr)
check(lines(md + '/kubectl.log') == [md + '/rt/kubeconfig|--request-timeout=20s get nodes -o json'], 'kubectl is called with KUBECONFIG=$RUNNER_TEMP/kubeconfig and --request-timeout=20s get nodes -o json', str(lines(md + '/kubectl.log')))

# ---------- 4. pods loop ----------
# The article's snippet is trimmed: the literal '...' line is removed, and k() is defined to call a fake kubectl.
PODS = r'''k() { kubectl "$@"; }
APPLY=$1
for phase in Failed Succeeded; do
  list="$(k get pods -A --field-selector="status.phase==$phase" \
    -o jsonpath='{range .items[*]}{.metadata.namespace}/{.metadata.name}{"\n"}{end}')"
  if $APPLY; then k delete pods -A --field-selector="status.phase==$phase" --wait=false; fi
done
'''
pd = os.path.join(BASE, 'pods')
write(pd + '/bin/kubectl', '#!/bin/bash\nprintf "%s\\t" "$@" >> "$DIR/kubectl.log"; echo >> "$DIR/kubectl.log"\n[ "$1" = get ] && echo ns1/pod-a\nexit 0\n', 0o755)
write(pd + '/pods.sh', PODS)
JP = r'jsonpath={range .items[*]}{.metadata.namespace}/{.metadata.name}{"\n"}{end}'


def calls(mode):
    lg = pd + '/kubectl.log'
    if os.path.exists(lg):
        os.remove(lg)
    run(['bash', pd + '/pods.sh', mode], env={'DIR': pd, 'PATH': pd + '/bin:' + os.environ['PATH']})
    return [l.rstrip('\t').split('\t') for l in lines(lg)]


gets = [['get', 'pods', '-A', '--field-selector=status.phase==Failed', '-o', JP],
        ['get', 'pods', '-A', '--field-selector=status.phase==Succeeded', '-o', JP]]
dels = [['delete', 'pods', '-A', '--field-selector=status.phase==Failed', '--wait=false'],
        ['delete', 'pods', '-A', '--field-selector=status.phase==Succeeded', '--wait=false']]
c = calls('false')
check(c == gets, 'dry run (APPLY=false): lists Failed then Succeeded pods and never calls delete', str(c))
c = calls('true')
check(c == [gets[0], dels[0], gets[1], dels[1]], 'apply (APPLY=true): lists then deletes Failed pods, then Succeeded pods, with --wait=false', str(c))

# ---------- 5. YAML snippets ----------
WF = '''on:
  schedule:
    - cron: '30 0 * * *'   # 06:00 IST
  workflow_dispatch:
    inputs:
      dry_run:
        description: Only list what would go (no --apply)
        type: boolean
        default: false
      only:
        description: Steps (--only), comma-separated from pods, nodes
        type: string
        default: pods,nodes

# Never two at once, and never cancel one: a cancelled run could leave a node half cleaned.
concurrency:
  group: disk-cleanup
  cancel-in-progress: false
'''
KUBELET = '''apiVersion: kubelet.config.k8s.io/v1beta1
kind: KubeletConfiguration
imageGCHighThresholdPercent: 75
imageGCLowThresholdPercent: 65
imageMaximumGCAge: 168h
'''
yd = os.path.join(BASE, 'yaml')
write(yd + '/wf.yml', WF)
write(yd + '/kubelet.yaml', KUBELET)


def yq_json(p):
    for cmd in (['yq', '-o=json', '.', p], ['yq', '.', p]):
        try:
            r = run(cmd)
            return json.loads(r.stdout)
        except Exception:
            continue
    return None


w = yq_json(yd + '/wf.yml')
check(w is not None, 'workflow snippet is valid YAML')
if w:
    on = w.get('on', w.get('true', w.get(True))) or {}
    check(on.get('schedule', [{}])[0].get('cron') == '30 0 * * *', 'schedule cron is "30 0 * * *"', str(on.get('schedule')))
    t = datetime.datetime(2024, 1, 1, 0, 30) + datetime.timedelta(hours=5, minutes=30)
    check((t.hour, t.minute) == (6, 0), '00:30 UTC is 06:00 in India (UTC+5:30)', str(t))
    inp = (on.get('workflow_dispatch') or {}).get('inputs', {})
    check(inp.get('dry_run', {}).get('type') == 'boolean' and inp.get('dry_run', {}).get('default') is False, 'dry_run input is boolean, default false', str(inp.get('dry_run')))
    check(inp.get('only', {}).get('type') == 'string' and inp.get('only', {}).get('default') == 'pods,nodes', 'only input is a string, default pods,nodes', str(inp.get('only')))
    cc = w.get('concurrency', {})
    check(cc.get('group') == 'disk-cleanup' and cc.get('cancel-in-progress') is False, 'concurrency group disk-cleanup with cancel-in-progress false', str(cc))
k = yq_json(yd + '/kubelet.yaml')
check(k is not None and k.get('kind') == 'KubeletConfiguration' and k.get('imageGCHighThresholdPercent') == 75 and k.get('imageGCLowThresholdPercent') == 65 and k.get('imageMaximumGCAge') == '168h', 'kubelet drop-in parses with 75 / 65 / 168h', str(k))
check(168 / 24 == 7, 'imageMaximumGCAge 168h is one week (7 days)')

print('failures:', fails)
sys.exit(1 if fails else 0)
