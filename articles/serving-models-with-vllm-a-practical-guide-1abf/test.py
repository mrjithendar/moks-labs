import json, os, subprocess, sys, tempfile, string

base = tempfile.mkdtemp(dir=os.environ.get('TMPDIR', '/tmp'))
env = dict(os.environ)
env['KUBECONFIG'] = os.path.join(base, 'no-kubeconfig')
fails = 0


def run(cmd):
    try:
        p = subprocess.run(cmd, capture_output=True, text=True, timeout=60, env=env, cwd=base)
        return p.returncode, p.stdout, p.stderr
    except Exception as e:
        return 99, '', repr(e)


def check(stmt, cond, detail=''):
    global fails
    if cond:
        print('ok     ' + stmt)
    else:
        fails += 1
        print('NOT OK ' + stmt + ('  -> ' + detail if detail else ''))


def w(name, text):
    p = os.path.join(base, name)
    with open(p, 'w') as f:
        f.write(text)
    return p


def objs(text):
    dec = json.JSONDecoder()
    i = 0
    out = []
    while True:
        while i < len(text) and text[i].isspace():
            i += 1
        if i >= len(text):
            break
        o, i = dec.raw_decode(text, i)
        if isinstance(o, dict) and o.get('kind') == 'List':
            out += o['items']
        else:
            out.append(o)
    return out


print(run(['kubectl', 'version', '--client'])[1].strip())
rcv, outv, _ = run(['promtool', '--version'])
print(outv.splitlines()[0] if outv else 'promtool: no version')
print('python', sys.version.split()[0])

# ---------- node label and GPU path (run with --local: no cluster here) ----------
nodes = w('nodes.yaml', '''apiVersion: v1
kind: Node
metadata:
  name: node1
status:
  allocatable:
    cpu: "8"
    "nvidia.com/gpu": "4"
---
apiVersion: v1
kind: Node
metadata:
  name: node2
status:
  allocatable:
    cpu: "8"
''')

rc, out, err = run(['kubectl', 'label', '--local', '-f', nodes, 'accelerator=example-gpu-x100', '-o', 'json'])
try:
    ns = {o['metadata']['name']: o for o in objs(out)}
    labels = ns['node1']['metadata'].get('labels', {})
    check('kubectl label ... accelerator=example-gpu-x100 sets that label on the node',
          labels.get('accelerator') == 'example-gpu-x100', 'labels=%r' % labels)
except Exception as e:
    check('kubectl label ... accelerator=example-gpu-x100 sets that label on the node', False,
          'rc=%s err=%s exc=%r' % (rc, err.strip()[:300], e))

# Changed to run here: custom-columns needs 'kubectl get' and a cluster. The jsonpath printer is used
# instead, with the same escaped-dot path as the article's column (.status.allocatable.nvidia\.com/gpu).
JP = r'{.metadata.name} {.status.allocatable.nvidia\.com/gpu}{"\n"}'
rc, out, err = run(['kubectl', 'label', '--local', '-f', nodes, 'accelerator=example-gpu-x100', '-o', 'jsonpath=' + JP])
rows = {}
for line in out.splitlines():
    t = line.split()
    if t and t[0] in ('node1', 'node2'):
        rows[t[0]] = t[1] if len(t) > 1 else ''
check('the escaped-dot path .status.allocatable.nvidia\\.com/gpu gives the allocatable GPU count (4) for a GPU node',
      rows.get('node1') == '4', 'rc=%s out=%r err=%r' % (rc, out[:300], err.strip()[:200]))
check('a node that does not report the resource gives no value for that path',
      rows.get('node2') == '', 'rows=%r' % rows)

# ---------- the deployment manifest, rendered like envsubst ----------
MANIFEST = '''# vllm-deployment.yaml
apiVersion: apps/v1
kind: Deployment
metadata:
  name: vllm
  labels:
    app: vllm
spec:
  replicas: 1
  selector:
    matchLabels:
      app: vllm
  template:
    metadata:
      labels:
        app: vllm
    spec:
      nodeSelector:
        accelerator: example-gpu-x100
      containers:
        - name: vllm
          image: ${VLLM_IMAGE}
          args: ${VLLM_ARGS_JSON}
          ports:
            - name: http
              containerPort: ${VLLM_PORT}
          resources:
            limits:
              nvidia.com/gpu: 1
          startupProbe:
            httpGet:
              path: ${VLLM_HEALTH_PATH}
              port: http
            failureThreshold: 30
            periodSeconds: 10
          readinessProbe:
            httpGet:
              path: ${VLLM_HEALTH_PATH}
              port: http
            periodSeconds: 10
          livenessProbe:
            httpGet:
              path: ${VLLM_HEALTH_PATH}
              port: http
            failureThreshold: 1
            periodSeconds: 10
---
apiVersion: v1
kind: Service
metadata:
  name: vllm
spec:
  selector:
    app: vllm
  ports:
    - name: http
      port: 80
      targetPort: http
'''
# envsubst is not available; string.Template substitutes ${VAR} the same way. Values are made up.
rendered = string.Template(MANIFEST).substitute(
    VLLM_IMAGE='registry.example.com/vllm:test',
    VLLM_ARGS_JSON='["--model", "tiny-model"]',
    VLLM_PORT='8000',
    VLLM_HEALTH_PATH='/ready-path')
mf = w('vllm-deployment.yaml', rendered)
rc, out, err = run(['kubectl', 'label', '--local', '-f', mf, 'probe-test=1', '-o', 'json'])
dep = svc = None
try:
    for o in objs(out):
        if o['kind'] == 'Deployment':
            dep = o
        if o['kind'] == 'Service':
            svc = o
except Exception as e:
    print('could not parse kubectl output', repr(e), err.strip()[:300])
check('the rendered manifest is read as a Deployment and a Service', dep is not None and svc is not None,
      'rc=%s err=%s' % (rc, err.strip()[:300]))

if dep and svc:
    spec = dep['spec']['template']['spec']
    c = spec['containers'][0]
    res = c.get('resources', {})
    check('the GPU appears only under limits (limits nvidia.com/gpu = 1, no requests entry)',
          res.get('limits', {}).get('nvidia.com/gpu') in (1, '1') and 'nvidia.com/gpu' not in res.get('requests', {}),
          'resources=%r' % res)
    sp = c['startupProbe']
    check('startup budget failureThreshold x periodSeconds = 30 x 10 = 300 seconds',
          sp['failureThreshold'] * sp['periodSeconds'] == 300, 'probe=%r' % sp)
    ports = [c[k]['httpGet']['port'] for k in ('startupProbe', 'readinessProbe', 'livenessProbe')]
    check('all three probes use the named port http', ports == ['http'] * 3, 'ports=%r' % ports)
    cp = c['ports'][0]
    check('the container port is named http and carries the number', cp['name'] == 'http' and cp['containerPort'] == 8000, repr(cp))
    paths = {c[k]['httpGet']['path'] for k in ('startupProbe', 'readinessProbe', 'livenessProbe')}
    check('all three probes use the same health path', len(paths) == 1, repr(paths))
    check('the liveness probe has failureThreshold 1', c['livenessProbe'].get('failureThreshold') == 1, repr(c['livenessProbe']))
    tl = dep['spec']['template']['metadata']['labels']
    check('Deployment selector matches the pod labels', all(tl.get(k) == v for k, v in dep['spec']['selector']['matchLabels'].items()), repr(tl))
    check('Service selector matches the pod labels', all(tl.get(k) == v for k, v in svc['spec']['selector'].items()), repr(tl))
    sport = svc['spec']['ports'][0]
    check('Service targetPort refers to the container port name http', sport['targetPort'] == cp['name'], repr(sport))
    check('nodeSelector uses the same accelerator label as the kubectl label example',
          spec.get('nodeSelector') == {'accelerator': 'example-gpu-x100'}, repr(spec.get('nodeSelector')))
    check('args is the JSON array substituted in', c.get('args') == ['--model', 'tiny-model'], repr(c.get('args')))

# ---------- the two PromQL queries, evaluated with promtool on made-up series ----------
w('rules.yml', 'groups:\n  - name: g\n    rules:\n      - record: dummy:one\n        expr: vector(1)\n')

Q1 = '''# Share of calls to the vLLM backend that did not produce a usable answer, over 5 minutes
sum(rate(llm_requests_total{provider="vllm", outcome!="ok"}[5m]))
/
sum(rate(llm_requests_total{provider="vllm"}[5m]))
'''
Q2 = '''# Seconds since the caller last got a usable answer from vLLM
time() - llm_last_usable_answer_timestamp_seconds{provider="vllm"}
'''


def indent(s):
    return ''.join('          ' + l + '\n' for l in s.splitlines())


t1 = '''rule_files:
  - rules.yml
evaluation_interval: 1m
tests:
  - interval: 1m
    input_series:
      - series: 'llm_requests_total{provider="vllm",model="m1",outcome="ok"}'
        values: '1000+8x20'
      - series: 'llm_requests_total{provider="vllm",model="m1",outcome="unusable"}'
        values: '1000+1x20'
      - series: 'llm_requests_total{provider="vllm",model="m1",outcome="error"}'
        values: '1000+1x20'
      - series: 'llm_requests_total{provider="other",model="m2",outcome="error"}'
        values: '1000+100x20'
    promql_expr_test:
      - expr: |
''' + indent(Q1) + '''        eval_time: 15m
        exp_samples:
          - labels: '{}'
            value: 0.2
'''
t2 = '''rule_files:
  - rules.yml
evaluation_interval: 1m
tests:
  - interval: 1m
    input_series:
      - series: 'llm_last_usable_answer_timestamp_seconds{provider="vllm"}'
        values: '540x20'
      - series: 'llm_last_usable_answer_timestamp_seconds{provider="other"}'
        values: '100x20'
    promql_expr_test:
      - expr: |
''' + indent(Q2) + '''        eval_time: 15m
        exp_samples:
          - labels: '{provider="vllm"}'
            value: 360
'''
w('t1.yml', t1)
w('t2.yml', t2)
rc, out, err = run(['promtool', 'test', 'rules', 't1.yml'])
check('query 1 gives the non-ok share for provider vllm only (2 of 10 calls = 0.2, other provider ignored)',
      rc == 0 and 'SUCCESS' in out, 'rc=%s %s %s' % (rc, out.strip()[:500], err.strip()[:500]))
rc, out, err = run(['promtool', 'test', 'rules', 't2.yml'])
check('query 2 gives seconds since the last usable answer (900 - 540 = 360) for provider vllm',
      rc == 0 and 'SUCCESS' in out, 'rc=%s %s %s' % (rc, out.strip()[:500], err.strip()[:500]))

print('failures:', fails)
sys.exit(1 if fails else 0)
