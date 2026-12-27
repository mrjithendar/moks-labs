import os, shutil, subprocess, sys, tempfile

fails = 0
NL = chr(10)


def check(ok, what, seen=''):
    global fails
    if ok:
        print('ok', what)
    else:
        fails += 1
        print('NOT OK', what, '| seen:', seen)


def run(cmd, inp=None, cwd=None):
    return subprocess.run(cmd, input=inp, capture_output=True, text=True, cwd=cwd, timeout=100)


def norm(text):
    return [' '.join(l.split()) for l in text.splitlines() if l.strip()]


print('python', sys.version.split()[0])
print((run(['promtool', '--version']).stdout.splitlines() or ['?'])[0])
here = os.getcwd()
script = os.path.join(here, 'cardinality.py')
tmp = tempfile.mkdtemp(dir=os.environ.get('TMPDIR'))
ROUTES = ['/checkout', '/cart', '/search', '/login', '/products/{id}']


def page(users):
    out = ['# HELP http_requests_total Requests served.', '# TYPE http_requests_total counter']
    for u in range(users):
        for r in ROUTES:
            for c in ('200', '500'):
                out.append('http_requests_total{build="1.4.2",code="%s",route="%s",user_id="u%05d"} 57.150' % (c, r, u))
    return NL.join(out) + NL


try:
    # 1. the article's example: 10,000 users, 3 pods
    big = run(['python3', script, '--targets', '3'], inp=page(10000))
    seen = norm(big.stdout)
    expected = [
        '300000 series from 3 target(s), roughly 879 MiB at 3 KiB each',
        'http_requests_total: 300000 series',
        'LABEL VALUES SERIES WITHOUT IT LABELDROP',
        'user_id 10000 30 wrong: merges up to 10000 series into one',
        'route 5 60000 wrong: merges up to 5 series into one',
        'code 2 150000 wrong: merges up to 2 series into one',
        'build 1 300000 safe on this page',
    ]
    check(big.returncode == 0, 'cardinality.py runs on a 100,000 series page', big.stderr[-300:])
    for e in expected:
        check(e in seen, 'script prints: ' + e, seen)
    check(seen == expected, 'script output has exactly these lines in this order', seen)

    # 2. small page
    small = run(['python3', script], inp=page(3))
    s = norm(small.stdout)
    check('user_id 3 10 wrong: merges up to 3 series into one' in s, 'small page: user_id leaves 10 series and labeldrop is wrong', s)
    check('build 1 30 safe on this page' in s, 'small page: build is safe to drop', s)

    # 3. empty input
    empty = run(['python3', script], inp='')
    check(empty.returncode != 0 and 'no metrics found on standard input' in empty.stderr, 'empty input stops with a message', (empty.returncode, empty.stderr))

    # 4. promtool on the article's alert rules
    alerts = '''groups:
  - name: cardinality
    rules:
      - alert: LabelsMergedDuringScrape
        expr: increase(prometheus_tsdb_duplicate_samples_total[10m]) > 0
        for: 10m
        annotations:
          summary: "{{ $labels.instance }} throws samples away because several series have the same labels. Look for a labeldrop"
      - alert: ScrapeOverSampleLimit
        expr: increase(prometheus_target_scrapes_exceeded_sample_limit_total[10m]) > 0
        annotations:
          summary: "{{ $labels.instance }} rejects whole scrapes, because a target sends more samples than sample_limit"
      - alert: SeriesGrowFast
        expr: prometheus_tsdb_head_series > 1.5 * (prometheus_tsdb_head_series offset 1d)
        for: 30m
        annotations:
          summary: "{{ $labels.instance }} holds 50% more series than a day ago"
'''
    open(os.path.join(tmp, 'alerts.yml'), 'w').write(alerts)
    r = run(['promtool', 'check', 'rules', 'alerts.yml'], cwd=tmp)
    check(r.returncode == 0 and '3 rules found' in r.stdout + r.stderr, 'promtool accepts all three alert rules', r.stdout + r.stderr)

    # 5. scrape config with labeldrop and sample_limit
    conf = '''scrape_configs:
  - job_name: shop
    sample_limit: 5000
    static_configs:
      - targets: ["shop:8080"]
    metric_relabel_configs:
      - regex: user_id
        action: labeldrop
'''
    open(os.path.join(tmp, 'prom.yml'), 'w').write(conf)
    r = run(['promtool', 'check', 'config', 'prom.yml'], cwd=tmp)
    check(r.returncode == 0, 'promtool accepts the labeldrop scrape config with sample_limit', r.stdout + r.stderr)

    # 6. PromQL checks with promtool unit tests
    rec = '''groups:
  - name: shop
    interval: 30s
    rules:
      - record: job_route_code:http_requests:rate5m
        expr: sum without (user_id, instance, build) (rate(http_requests_total[5m]))
'''
    open(os.path.join(tmp, 'record_rules.yml'), 'w').write(rec)
    SER = 'http_requests_total{build="1.4.2",code="200",instance="shop:8080",route="/checkout",user_id="%s"}'

    def unit(name, expr, labels, value):
        series = ''.join('      - series: ' + chr(39) + SER % u + chr(39) + NL + '        values: ' + chr(39) + '0+60x20' + chr(39) + NL for u in ('u1', 'u2', 'u3'))
        q = chr(39)
        text = ('rule_files:' + NL + '  - record_rules.yml' + NL + 'evaluation_interval: 1m' + NL + 'tests:' + NL + '  - interval: 1m' + NL + '    input_series:' + NL + series
                + '    promql_expr_test:' + NL + '      - expr: ' + q + expr + q + NL + '        eval_time: 10m' + NL + '        exp_samples:' + NL
                + '          - labels: ' + q + labels + q + NL + '            value: ' + str(value) + NL)
        open(os.path.join(tmp, name), 'w').write(text)
        return run(['promtool', 'test', 'rules', name], cwd=tmp)

    r = unit('t1.yml', 'max(count without (user_id) (http_requests_total))', '{}', 3)
    check(r.returncode == 0, 'max(count without (user_id) ...) is 3 when 3 users would merge', r.stdout + r.stderr)
    r = unit('t2.yml', 'max(count without (build) (http_requests_total))', '{}', 1)
    check(r.returncode == 0, 'max(count without (build) ...) is 1, so dropping build is safe', r.stdout + r.stderr)
    r = unit('t3.yml', 'job_route_code:http_requests:rate5m', 'job_route_code:http_requests:rate5m{code="200", route="/checkout"}', 3)
    check(r.returncode == 0, 'recording rule sums the 3 users into the right total of 3 requests a second', r.stdout + r.stderr)
    r = unit('t4.yml', 'max(count without (user_id) (http_requests_total))', '{}', 1)
    check(r.returncode != 0, 'control: the unit test fails when the wrong number (1) is expected', 'passed unexpectedly')
finally:
    shutil.rmtree(tmp, ignore_errors=True)

sys.exit(1 if fails else 0)
