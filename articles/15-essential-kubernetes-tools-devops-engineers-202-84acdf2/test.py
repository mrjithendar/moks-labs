import os, re, subprocess, sys, tempfile

tmp = tempfile.mkdtemp(dir=os.environ.get('TMPDIR', '/tmp'))
failed = []


def check(name, cond, seen=''):
    if cond:
        print('ok   ', name)
    else:
        print('NOT OK', name, '| seen:', seen[:600])
        failed.append(name)


def run(cmd, cwd=None):
    p = subprocess.run(cmd, cwd=cwd, capture_output=True, text=True, timeout=120)
    return p.returncode, p.stdout + p.stderr


def write(rel, text):
    path = os.path.join(tmp, rel)
    os.makedirs(os.path.dirname(path), exist_ok=True)
    with open(path, 'w') as f:
        f.write(text)
    return path


print(run(['kubectl', 'version', '--client'])[1].strip())
print(run(['promtool', '--version'])[1].splitlines()[0])

# ---- Kustomize ----
# base kustomization is copied from the article; deployment.yaml and service.yaml
# are not in the article, so they are made up here (the Deployment uses the
# ConfigMap and the image named in the article's overlay).
write('kz/base/kustomization.yaml', """apiVersion: kustomize.config.k8s.io/v1beta1
kind: Kustomization
resources:
  - deployment.yaml
  - service.yaml
labels:
  - pairs:
      app.kubernetes.io/part-of: shop
configMapGenerator:
  - name: shop-web-config
    literals:
      - LOG_LEVEL=info
""")
write('kz/base/deployment.yaml', """apiVersion: apps/v1
kind: Deployment
metadata:
  name: shop-web
spec:
  replicas: 1
  selector:
    matchLabels:
      app: shop-web
  template:
    metadata:
      labels:
        app: shop-web
    spec:
      containers:
        - name: web
          image: registry.example.com/shop/web:1.0.0
          envFrom:
            - configMapRef:
                name: shop-web-config
""")
write('kz/base/service.yaml', """apiVersion: v1
kind: Service
metadata:
  name: shop-web
spec:
  selector:
    app: shop-web
  ports:
    - port: 80
""")
write('kz/overlays/production/kustomization.yaml', """apiVersion: kustomize.config.k8s.io/v1beta1
kind: Kustomization
namespace: shop
resources:
  - ../../base
images:
  - name: registry.example.com/shop/web
    newTag: "1.5.0"
patches:
  - path: replicas.yaml
configMapGenerator:
  - name: shop-web-config
    behavior: merge
    literals:
      - LOG_LEVEL=warn
""")
write('kz/overlays/production/replicas.yaml', """apiVersion: apps/v1
kind: Deployment
metadata:
  name: shop-web
spec:
  replicas: 3
  template:
    spec:
      containers:
        - name: web
          resources:
            requests:
              cpu: 250m
              memory: 256Mi
            limits:
              memory: 512Mi
""")

rc, out = run(['kubectl', 'kustomize', 'overlays/production'], cwd=os.path.join(tmp, 'kz'))
check('kubectl kustomize overlays/production succeeds', rc == 0, out)
check('overlay renders 3 replicas', 'replicas: 3' in out, out)
check('overlay renders image tag 1.5.0', 'image: registry.example.com/shop/web:1.5.0' in out, out)
check('overlay renders namespace shop', len(re.findall(r'namespace: shop$', out, re.M)) >= 3, out)
check('overlay renders LOG_LEVEL=warn', 'LOG_LEVEL: warn' in out and 'LOG_LEVEL: info' not in out, out)
check('patch adds requests cpu 250m / memory 256Mi and limit 512Mi',
      'cpu: 250m' in out and 'memory: 256Mi' in out and 'memory: 512Mi' in out, out)
hashed = re.findall(r'name: shop-web-config-[a-z0-9]+$', out, re.M)
check('generator appends a content hash to the ConfigMap name and the Deployment reference is rewritten',
      len(hashed) >= 2 and not re.search(r'name: shop-web-config$', out, re.M), out)
check('base label app.kubernetes.io/part-of: shop is applied', 'app.kubernetes.io/part-of: shop' in out, out)

# ---- Prometheus ----
rules = """groups:
  - name: shop-web
    rules:
      - record: job:http_server_requests:rate5m
        expr: sum by (job) (rate(http_server_requests_total[5m]))
      - alert: ShopWebHighErrorRatio
        expr: |
          sum(rate(http_server_requests_total{job="shop-web", status="5xx"}[5m]))
            / sum(rate(http_server_requests_total{job="shop-web"}[5m])) > 0.05
        for: 10m
        labels:
          severity: critical
        annotations:
          summary: "More than 5% of shop-web requests fail"
      - alert: ContainerRestarting
        expr: increase(kube_pod_container_status_restarts_total{namespace="shop"}[15m]) > 2
        labels:
          severity: warning
        annotations:
          summary: "{{ $labels.pod }}/{{ $labels.container }} restarted {{ $value | humanize }} times in 15 min"
"""
write('prom/rules.yml', rules)
rc, out = run(['promtool', 'check', 'rules', 'rules.yml'], cwd=os.path.join(tmp, 'prom'))
check('PrometheusRule groups pass promtool check rules (3 rules)', rc == 0 and '3 rules found' in out, out)

write('prom/test.yml', """rule_files:
  - rules.yml
evaluation_interval: 1m
tests:
  - interval: 1m
    input_series:
      - series: 'http_server_requests_total{job="shop-web", status="5xx"}'
        values: '0+10x30'
      - series: 'http_server_requests_total{job="shop-web", status="2xx"}'
        values: '0+90x30'
    alert_rule_test:
      - eval_time: 5m
        alertname: ShopWebHighErrorRatio
        exp_alerts: []
      - eval_time: 20m
        alertname: ShopWebHighErrorRatio
        exp_alerts:
          - exp_labels:
              severity: critical
            exp_annotations:
              summary: "More than 5% of shop-web requests fail"
""")
rc, out = run(['promtool', 'test', 'rules', 'test.yml'], cwd=os.path.join(tmp, 'prom'))
check('ShopWebHighErrorRatio is not firing at 5m (pending) and fires at 20m with 10% 5xx', rc == 0, out)

write('prom/prometheus.yml', """scrape_configs:
  - job_name: kubernetes-pods
    kubernetes_sd_configs:
      - role: pod
    relabel_configs:
      - source_labels: [__meta_kubernetes_pod_annotation_prometheus_io_scrape]
        regex: "true"
        action: keep
      - source_labels: [__meta_kubernetes_pod_annotation_prometheus_io_path]
        regex: (.+)
        target_label: __metrics_path__
      - source_labels: [__meta_kubernetes_namespace]
        target_label: namespace
      - source_labels: [__meta_kubernetes_pod_name]
        target_label: pod
""")
rc, out = run(['promtool', 'check', 'config', 'prometheus.yml'], cwd=os.path.join(tmp, 'prom'))
check('the kubernetes-pods scrape job is a valid Prometheus config', rc == 0, out)

if failed:
    print('FAILED:', len(failed))
    sys.exit(1)
print('all passed')
