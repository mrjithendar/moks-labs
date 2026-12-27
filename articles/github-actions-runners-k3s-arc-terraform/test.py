import subprocess, os, hashlib, json, sys, tempfile, shutil

NL = chr(10)
fails = 0
dirs = []


def check(ok, what, seen=''):
    global fails
    if ok:
        print('ok', what)
    else:
        fails += 1
        print('NOT OK', what, '| seen:', repr(seen)[:500])


def run(args, cwd=None):
    return subprocess.run(args, cwd=cwd, capture_output=True, text=True, timeout=60)


for c in (['bash', '--version'], ['yq', '--version'], ['sed', '--version'], ['python3', '--version']):
    try:
        o = run(c)
        print((o.stdout or o.stderr).splitlines()[0])
    except Exception as e:
        print(c[0], 'version unknown', e)

SCRIPT = open('check_tag.sh').read()

VALUES = '''# deploy/minikube/runners/values.yaml (comments trimmed)
# minRunners:
# maxRunners:

template:
  spec:
    initContainers:
      - name: init-dind-externals
        image: ghcr.io/mrjithendar/mk4-runner:2.338.2-48743dc57f6a
        command: ["cp"]
        args: ["-r", "/home/runner/externals/.", "/home/runner/tmpDir/"]
        volumeMounts:
          - name: dind-externals
            mountPath: /home/runner/tmpDir
      - name: dind
        image: docker:29.9.2-dind # the runner image's Docker CLI version
        args: ["dockerd", "--host=unix:///var/run/docker.sock", "--group=$(DOCKER_GROUP_GID)"]
        env:
          - name: DOCKER_GROUP_GID
            value: "123" # group docker in the runner image; the runner user is in it
        securityContext:
          privileged: true
        restartPolicy: Always
        startupProbe:
          exec:
            command: ["docker", "info"]
          initialDelaySeconds: 0
          failureThreshold: 24
          periodSeconds: 5
        volumeMounts:
          - name: work
            mountPath: /home/runner/_work
          - name: tmp
            mountPath: /tmp
          - name: dind-sock
            mountPath: /var/run
          - name: dind-externals
            mountPath: /home/runner/externals
          - name: dind-storage
            mountPath: /var/lib/docker
    containers:
      - name: runner
        image: ghcr.io/mrjithendar/mk4-runner:2.338.2-48743dc57f6a
        command: ["/home/runner/run.sh"]
        env:
          - name: DOCKER_HOST
            value: unix:///var/run/docker.sock
          - name: RUNNER_WAIT_FOR_DOCKER_IN_SECONDS
            value: "120"
        volumeMounts:
          - name: work
            mountPath: /home/runner/_work
          - name: tmp
            mountPath: /tmp
          - name: dind-sock
            mountPath: /var/run
    volumes:
      - name: work
        emptyDir: {}
      - name: tmp
        emptyDir: {}
      - name: dind-sock
        emptyDir: {}
      - name: dind-externals
        emptyDir: {}
      - name: dind-storage
        emptyDir: {}
'''

DOCKERFILE = 'FROM ghcr.io/actions/actions-runner:2.338.2' + NL + NL + 'USER root' + NL + 'RUN echo hello' + NL + 'USER runner' + NL


def setup(dockerfile, values):
    d = tempfile.mkdtemp(dir=os.environ.get('TMPDIR'))
    dirs.append(d)
    os.makedirs(os.path.join(d, 'deploy/minikube/runners/image'))
    with open(os.path.join(d, 'deploy/minikube/runners/image/Dockerfile'), 'w') as f:
        f.write(dockerfile)
    with open(os.path.join(d, 'deploy/minikube/runners/values.yaml'), 'w') as f:
        f.write(values)
    return d


def run_script(d, text):
    with open(os.path.join(d, 'check.sh'), 'w') as f:
        f.write(text)
    return run(['bash', 'check.sh'], d)


def tag_for(dockerfile):
    return 'ghcr.io/mrjithendar/mk4-runner:2.338.2-' + hashlib.sha256(dockerfile.encode()).hexdigest()[:12]


want = tag_for(DOCKERFILE)
one = 'template:' + NL + '  spec:' + NL + '    containers:' + NL + '      - name: runner' + NL + '        image: ' + want + NL
two = one.replace('    containers:', '    initContainers:' + NL + '      - name: init' + NL + '        image: ' + want + NL + '    containers:')

# A: one image line, tag = runner version + first 12 hex of Dockerfile sha256
d = setup(DOCKERFILE, one)
r = run_script(d, SCRIPT)
check(r.returncode == 0, 'tag check passes when values.yaml names runner-version + 12 hex of the Dockerfile SHA-256 once', r.stdout + r.stderr)

# B: changed Dockerfile
d = setup(DOCKERFILE + '# changed' + NL, one)
r = run_script(d, SCRIPT)
new_want = tag_for(DOCKERFILE + '# changed' + NL)
check(r.returncode == 1 and ('must be ' + new_want + ' ') in r.stdout and new_want != want,
      'a changed Dockerfile gives a new tag, so the old tag in values.yaml is refused', r.stdout)

# C: no image line
d = setup(DOCKERFILE, 'template: {}' + NL)
r = run_script(d, SCRIPT)
check(r.returncode == 1 and r.stdout.rstrip().endswith('not missing'), 'a values.yaml without the image reports missing', r.stdout)

# D: two image lines (init container with the same image)
d = setup(DOCKERFILE, two)
r = run_script(d, SCRIPT)
lines = r.stdout.splitlines()
prefix = '::error file=deploy/minikube/runners/values.yaml::the runner image must be ' + want + ' (the Dockerfile changed), not ' + want
check(r.returncode == 1 and len(lines) == 2 and lines[0] == prefix and lines[1] == want,
      'with the tag on two lines the check fails with an error that shows the same tag twice (first line looks identical)', r.stdout)

# E: the proposed fix sort -u
fixed = SCRIPT.replace('runners/values.yaml)', 'runners/values.yaml | sort -u)')
check(fixed != SCRIPT, 'the sort -u edit was applied to the have= line')
r = run_script(d, fixed)
check(r.returncode == 0, 'comparing unique values (sort -u) makes the check pass with two identical image lines', r.stdout + r.stderr)

# F: the article's actual values.yaml
d = setup(DOCKERFILE, VALUES)
vp = os.path.join(d, 'deploy/minikube/runners/values.yaml')
sedr = run(['sed', '-nE', 's#^ *image: (ghcr\\.io/mrjithendar/mk4-runner:[^ ]+)$#\\1#p', vp])
sl = sedr.stdout.splitlines()
real = 'ghcr.io/mrjithendar/mk4-runner:2.338.2-48743dc57f6a'
check(sl == [real, real], 'the article values.yaml has exactly two mk4-runner image lines (init container and runner), dind line not matched', sedr.stdout + sedr.stderr)
r = run_script(d, SCRIPT)
l2 = r.stdout.splitlines()
check(r.returncode == 1 and len(l2) == 2 and l2[0].endswith('not ' + real) and l2[1] == real,
      'the tag check run against the article values.yaml prints the tag twice and fails', r.stdout)


def load_yaml(path):
    for args in (['yq', '-o=json', '.', path], ['yq', '.', path]):
        try:
            o = run(args)
            if o.returncode == 0:
                return json.loads(o.stdout)
        except Exception:
            pass
    return None


data = load_yaml(vp)
check(data is not None, 'values.yaml from the article parses as YAML')
if data is not None:
    check('minRunners' not in data and 'maxRunners' not in data, 'minRunners and maxRunners are unset', list(data.keys()))
    spec = data['template']['spec']
    init = spec['initContainers']
    run_c = spec['containers'][0]
    dind = init[1]
    import re
    check(re.match(r'^docker:[0-9.]+-dind$', dind['image']) is not None, 'dind image is pinned as docker:<version>-dind', dind['image'])
    check(dind['securityContext']['privileged'] is True and dind['restartPolicy'] == 'Always', 'dind is privileged and a native sidecar (restartPolicy Always)')
    others = [c['name'] for c in init + spec['containers'] if c is not dind and c.get('securityContext', {}).get('privileged')]
    check(others == [], 'only the dind sidecar is privileged', others)
    sp = dind['startupProbe']
    check(sp['exec']['command'] == ['docker', 'info'] and sp['failureThreshold'] == 24 and sp['periodSeconds'] == 5,
          'startup probe runs docker info up to 24 times, 5 seconds apart', sp)
    renv = {e['name']: e['value'] for e in run_c['env']}
    check(renv.get('RUNNER_WAIT_FOR_DOCKER_IN_SECONDS') == '120', 'the runner waits up to 120 seconds for Docker', renv)
    check(renv.get('DOCKER_HOST') == 'unix:///var/run/docker.sock' and '--host=unix:///var/run/docker.sock' in dind['args'],
          'runner DOCKER_HOST points at the socket dockerd listens on', renv)
    denv = {e['name']: e['value'] for e in dind['env']}
    check(denv.get('DOCKER_GROUP_GID') == '123' and '--group=$(DOCKER_GROUP_GID)' in dind['args'], 'dockerd socket group comes from DOCKER_GROUP_GID=123')

    def mounts(c):
        return {m['name']: m['mountPath'] for m in c['volumeMounts']}
    dm, rm = mounts(dind), mounts(run_c)
    same = all(dm.get(n) == rm.get(n) and dm.get(n) is not None for n in ('work', 'tmp', 'dind-sock'))
    check(same and dm['work'] == '/home/runner/_work' and dm['tmp'] == '/tmp', 'workspace, /tmp and the docker socket are mounted at the same paths in dind and runner', (dm, rm))
    vols = {v['name']: v for v in spec['volumes']}
    check(all(v == {'name': n, 'emptyDir': {}} for n, v in vols.items()) and len(vols) == 5, 'all five volumes are plain emptyDir', vols)
    used = set()
    for c in init + spec['containers']:
        used |= set(mounts(c).keys())
    check(used <= set(vols), 'every mounted volume is declared', used - set(vols))
    check(dm['dind-storage'] == '/var/lib/docker', 'docker storage /var/lib/docker is on an emptyDir volume')
    check(init[0]['image'] == run_c['image'], 'the init container uses the same image as the runner container', (init[0]['image'], run_c['image']))

for x in dirs:
    shutil.rmtree(x, ignore_errors=True)
print('failures:', fails)
sys.exit(1 if fails else 0)
