import os, sys, json, subprocess, tempfile, time, types

NL = chr(10)
base = tempfile.mkdtemp(dir=os.environ.get('TMPDIR'))
fails = 0


def check(ok, desc, detail=''):
    global fails
    if ok:
        print('ok', desc)
    else:
        fails += 1
        print('NOT OK', desc, '|', detail[:700].replace(NL, ' / '))


def run_pt(args, d):
    r = subprocess.run(['promtool'] + args, cwd=d, capture_output=True, text=True, timeout=120)
    return r.returncode == 0, r.stdout + r.stderr


def case(name, rules, tests):
    d = os.path.join(base, name)
    os.makedirs(d)
    open(d + '/rules.yml', 'w').write(rules)
    open(d + '/t.yml', 'w').write(tests)
    return run_pt(['test', 'rules', 't.yml'], d)


def check_rules(name, rules):
    d = os.path.join(base, name)
    os.makedirs(d)
    open(d + '/rules.yml', 'w').write(rules)
    return run_pt(['check', 'rules', 'rules.yml'], d)


def tests_text(interval, series, body):
    s = 'rule_files:' + NL + '  - rules.yml' + NL + 'evaluation_interval: 1m' + NL + 'tests:' + NL
    s += '  - interval: ' + interval + NL + '    input_series:' + NL
    for ser, vals in series:
        s += '      - series: ' + json.dumps(ser) + NL + '        values: ' + json.dumps(vals) + NL
    return s + body


def alert_item(t, name, labels=None, summary=None):
    s = '      - eval_time: ' + t + NL + '        alertname: ' + name + NL + '        exp_alerts:'
    if labels is None:
        return s + ' []' + NL
    s += NL + '          - exp_labels:' + NL
    for k, v in labels.items():
        s += '              ' + k + ': ' + json.dumps(v) + NL
    return s + '            exp_annotations:' + NL + '              summary: ' + json.dumps(summary) + NL


def alerts(*items):
    return '    alert_rule_test:' + NL + ''.join(items)


def expr_test(expr, t, labels, value):
    return ('    promql_expr_test:' + NL + '      - expr: ' + json.dumps(expr) + NL +
            '        eval_time: ' + t + NL + '        exp_samples:' + NL +
            '          - labels: ' + json.dumps(labels) + NL + '            value: ' + str(value) + NL)


def cs(app, vals):
    return ('llm_cost_dollars_total{provider="provider-a",model="model-a",app="%s"}' % app, vals)


def hist(metric, les, steps, model='model-a'):
    return [(metric + '_bucket{provider="provider-a",model="%s",le="%s"}' % (model, le), '0+%dx40' % s)
            for le, s in zip(les, steps)]


# ---- rules copied from the article (the latency group is joined into the same file) ----
RULES = '''groups:
  - name: llm-budget
    rules:
      - alert: LLMAdminBudgetBurningFast
        # 15 is the example monthly budget in dollars: replace it with yours
        expr: sum(increase(llm_cost_dollars_total{app="admin"}[1h])) * 24 * 30 / 15 > 2
        for: 5m
        labels:
          severity: page
        annotations:
          summary: "Admin AI spend is on pace to use the monthly budget at more than twice the even rate"
      - alert: AskTheBlogDailyCapNearlyReached
        # 0.8 is 80% of the example $1 daily cap: replace it with yours
        expr: sum(increase(llm_cost_dollars_total{app="ask_the_blog"}[1d])) > 0.8
        for: 5m
        labels:
          severity: warning
        annotations:
          summary: "Ask the Blog spend over the last day is above 80% of its cap"
  - name: llm-latency
    rules:
      - alert: LLMCallsSlow
        # 20 is an example limit in seconds, and also a bucket bound
        expr: |
          histogram_quantile(0.95,
            sum by (le, model) (rate(llm_call_duration_seconds_bucket[10m]))
          ) > 20
        for: 10m
        labels:
          severity: warning
        annotations:
          summary: "p95 of {{ $labels.model }} calls is above 20 seconds"
'''

# multiwindow form: the article's expression, without 'for'. Alert renamed so both can live in one file.
RULES_MW = '''groups:
  - name: llm-budget
    rules:
      - alert: LLMAdminBudgetBurningFast
        expr: sum(increase(llm_cost_dollars_total{app="admin"}[1h])) * 24 * 30 / 15 > 2
        for: 5m
        labels:
          severity: page
        annotations:
          summary: "single"
      - alert: LLMAdminBudgetBurningFastMW
        expr: |
          sum(increase(llm_cost_dollars_total{app="admin"}[1h])) * 24 * 30 / 15 > 2
          and
          sum(increase(llm_cost_dollars_total{app="admin"}[5m])) * 12 * 24 * 30 / 15 > 2
        labels:
          severity: page
        annotations:
          summary: "multi"
'''

ADMIN_SUM = 'Admin AI spend is on pace to use the monthly budget at more than twice the even rate'
DAILY_SUM = 'Ask the Blog spend over the last day is above 80% of its cap'

print(subprocess.run(['promtool', '--version'], capture_output=True, text=True).stdout.splitlines()[0])
print('python', sys.version.split()[0])

# ---- rule files are valid ----
ok, out = check_rules('chk1', RULES)
check(ok, 'promtool check rules accepts the budget and latency alert groups', out)
ok, out = check_rules('chk2', RULES_MW)
check(ok, 'promtool check rules accepts the multiwindow expression without for', out)

# ---- admin burn-rate alert ----
t = tests_text('1m', [cs('admin', '0+1x60')],
               alerts(alert_item('30m', 'LLMAdminBudgetBurningFast', {'severity': 'page'}, ADMIN_SUM)))
ok, out = case('admin_fire', RULES, t)
check(ok, 'admin alert fires when spend is far above twice the even monthly rate ($1/min)', out)

t = tests_text('1m', [cs('admin', '0+0.0011x120')],
               alerts(alert_item('90m', 'LLMAdminBudgetBurningFast', {'severity': 'page'}, ADMIN_SUM)))
ok, out = case('admin_burn3', RULES, t)
check(ok, 'admin alert fires at a burn rate of about 3 (above 2)', out)

t = tests_text('1m', [cs('admin', '0+0.0005x120')],
               alerts(alert_item('90m', 'LLMAdminBudgetBurningFast')))
ok, out = case('admin_burn14', RULES, t)
check(ok, 'admin alert stays quiet at a burn rate of about 1.4 (below 2)', out)

# ---- daily cap alert ----
t = tests_text('5m', [cs('ask_the_blog', '0+0.005x400')],
               alerts(alert_item('25h', 'AskTheBlogDailyCapNearlyReached', {'severity': 'warning'}, DAILY_SUM)))
ok, out = case('daily_fire', RULES, t)
check(ok, 'daily alert fires when about $1.44 is spent over a rolling day (above 0.8)', out)

t = tests_text('5m', [cs('ask_the_blog', '0+0.0015x400')],
               alerts(alert_item('25h', 'AskTheBlogDailyCapNearlyReached')))
ok, out = case('daily_quiet', RULES, t)
check(ok, 'daily alert stays quiet when about $0.43 is spent over a day (below 0.8)', out)

# ---- latency alert ----
LES = ['0.5', '1', '2', '5', '10', '20', '30', '60', '+Inf']
M = 'llm_call_duration_seconds'
LAT_LABELS = {'severity': 'warning', 'model': 'model-a'}
LAT_SUM = 'p95 of model-a calls is above 20 seconds'

t = tests_text('1m', hist(M, LES, [0, 0, 0, 0, 0, 0, 10, 10, 10]),
               alerts(alert_item('30m', 'LLMCallsSlow', LAT_LABELS, LAT_SUM)))
ok, out = case('lat_slow', RULES, t)
check(ok, 'latency alert fires when all calls take 20-30 s (p95 above 20 s), with model label in summary', out)

t = tests_text('1m', hist(M, LES, [10] * 9), alerts(alert_item('30m', 'LLMCallsSlow')))
ok, out = case('lat_fast', RULES, t)
check(ok, 'latency alert stays quiet when all calls are under 0.5 s', out)

# ---- PromQL queries ----
Q99 = 'histogram_quantile(0.99, sum by (le) (rate(llm_call_duration_seconds_bucket[5m])))'
t = tests_text('1m', hist(M, LES, [0, 0, 0, 0, 0, 0, 0, 0, 10]), expr_test(Q99, '20m', '{}', 60))
ok, out = case('inf', RULES, t)
check(ok, 'p99 is stuck at 60 (last finite bound) when observations fall in +Inf', out)

Q50 = 'histogram_quantile(0.5, sum by (le) (rate(llm_call_duration_seconds_bucket[5m])))'
t = tests_text('1m', hist(M, LES, [0, 0, 10, 10, 10, 10, 10, 10, 10]), expr_test(Q50, '20m', '{}', 1.5))
ok, out = case('p50', RULES, t)
check(ok, 'changing 0.95 to 0.5 gives the p50 (1.5 s for calls spread evenly in the 1-2 s bucket)', out)

TL = ['0.1', '0.25', '0.5', '1', '2', '5', '10', '+Inf']
QT = 'histogram_quantile(0.99, sum by (le, model) (rate(llm_time_to_first_token_seconds_bucket[5m])))'
# the article's query is wrapped so the float result is compared with a tolerance (promtool prints 0.7500000000000017)
QTW = 'abs(' + QT + ' - 0.75) < bool 1e-9'
t = tests_text('1m', hist('llm_time_to_first_token_seconds', TL, [0, 0, 98, 100, 100, 100, 100, 100]),
               expr_test(QTW, '20m', '{model="model-a"}', 1))
ok, out = case('ttft', RULES, t)
check(ok, 'time-to-first-token p99 query keeps the model label and interpolates inside the bucket (0.75 s)', out)

QR = 'sum by (model) (rate(llm_tokens_total{direction="output"}[5m]))'
t = tests_text('1m', [('llm_tokens_total{provider="provider-a",model="model-a",direction="output"}', '0+60x40'),
                      ('llm_tokens_total{provider="provider-a",model="model-a",direction="input"}', '0+600x40')],
               expr_test(QR, '20m', '{model="model-a"}', 1))
ok, out = case('tokens', RULES, t)
check(ok, 'output tokens per second query counts only direction=output (60 per minute = 1/s)', out)

# bool comparison added so the value can be compared exactly; the counter goes 0,10,20,30, reset, 10, 20
QI = 'sum(increase(llm_cost_dollars_total{app="admin"}[1h])) > bool 40'
t = tests_text('1m', [cs('admin', '0 10 20 30 0 10 20')], expr_test(QI, '6m', '{}', 1))
ok, out = case('reset', RULES, t)
check(ok, 'increase() copes with a counter reset (counts well over 40, not just 20)', out)

# ---- multiwindow ----
SER = [cs('admin', '0+1x10 10+0x50')]
t = tests_text('1m', SER, alerts(
    alert_item('30m', 'LLMAdminBudgetBurningFast', {'severity': 'page'}, 'single'),
    alert_item('30m', 'LLMAdminBudgetBurningFastMW')))
ok, out = case('mw_stop', RULES_MW, t)
check(ok, 'after the spending stops, the 1h rule still fires but the multiwindow rule does not', out)

t = tests_text('1m', [cs('admin', '0+1x60')], alerts(
    alert_item('30m', 'LLMAdminBudgetBurningFastMW', {'severity': 'page'}, 'multi')))
ok, out = case('mw_fire', RULES_MW, t)
check(ok, 'the multiwindow rule fires while the burn continues', out)

# ---- the Python sketch, run against a minimal stand-in for prometheus_client (not installed here) ----
class _Child:
    def __init__(self):
        self.value = 0.0
        self.obs = []

    def inc(self, n=1):
        self.value += n

    def observe(self, v):
        self.obs.append(v)


class _Metric:
    def __init__(self, name, doc, labelnames, buckets=None):
        self.name = name
        self.children = {}

    def labels(self, **kw):
        return self.children.setdefault(tuple(sorted(kw.items())), _Child())


fake = types.ModuleType('prometheus_client')
fake.Counter = _Metric
fake.Histogram = _Metric
sys.modules['prometheus_client'] = fake

CODE = '''
import time

from prometheus_client import Counter, Histogram

CONFIGURED_MODELS = [("provider-a", "model-a")]
APPS = ["admin", "ask_the_blog"]

PRICE_PER_MILLION = {
    ("provider-a", "model-a"): {"input": 1.00, "output": 5.00},
}

CALL_DURATION = Histogram(
    "llm_call_duration_seconds",
    "Total duration of a model call.",
    ["provider", "model"],
    buckets=[0.5, 1, 2, 5, 10, 20, 30, 60],
)
TIME_TO_FIRST_TOKEN = Histogram(
    "llm_time_to_first_token_seconds",
    "Time from sending a streamed request to the first token.",
    ["provider", "model"],
    buckets=[0.1, 0.25, 0.5, 1, 2, 5, 10],
)
TOKENS = Counter(
    "llm_tokens_total",
    "Tokens used, by direction.",
    ["provider", "model", "direction"],
)
COST = Counter(
    "llm_cost_dollars_total",
    "Estimated spend, priced from configured per-million rates.",
    ["provider", "model", "app"],
)

for provider, model in CONFIGURED_MODELS:
    CALL_DURATION.labels(provider=provider, model=model)
    TIME_TO_FIRST_TOKEN.labels(provider=provider, model=model)
    for direction in ("input", "output"):
        TOKENS.labels(provider=provider, model=model, direction=direction)
    for app in APPS:
        COST.labels(provider=provider, model=model, app=app)


def record_call(provider, model, app, started_at, first_token_at,
                input_tokens, output_tokens):
    """started_at and first_token_at are time.monotonic() values.
    first_token_at is None when the call was not streamed."""
    CALL_DURATION.labels(provider=provider, model=model).observe(
        time.monotonic() - started_at
    )
    if first_token_at is not None:
        TIME_TO_FIRST_TOKEN.labels(provider=provider, model=model).observe(
            first_token_at - started_at
        )

    TOKENS.labels(provider=provider, model=model, direction="input").inc(input_tokens)
    TOKENS.labels(provider=provider, model=model, direction="output").inc(output_tokens)

    rates = PRICE_PER_MILLION[(provider, model)]
    dollars = (
        input_tokens * rates["input"] / 1_000_000
        + output_tokens * rates["output"] / 1_000_000
    )
    COST.labels(provider=provider, model=model, app=app).inc(dollars)
'''
ns = {}
exec(compile(CODE, 'article', 'exec'), ns)
P = dict(provider='provider-a', model='model-a')

check(len(ns['COST'].children) == 2 and len(ns['TOKENS'].children) == 2 and
      len(ns['CALL_DURATION'].children) == 1 and len(ns['TIME_TO_FIRST_TOKEN'].children) == 1 and
      all(c.value == 0 for c in ns['COST'].children.values()),
      'series are created up front (2 cost, 2 token, 1+1 histogram series) at value 0 before any call',
      repr({k: len(ns[k].children) for k in ('COST', 'TOKENS', 'CALL_DURATION', 'TIME_TO_FIRST_TOKEN')}))

now = time.monotonic()
ns['record_call']('provider-a', 'model-a', 'admin', now - 2.0, None, 1000, 500)
tt = ns['TIME_TO_FIRST_TOKEN'].labels(**P).obs
cd = ns['CALL_DURATION'].labels(**P).obs
check(tt == [] and len(cd) == 1 and 1.9 < cd[0] < 2.6,
      'a non-streamed call (None) records the duration but nothing for time to first token',
      'ttft=%r duration=%r' % (tt, cd))
inp = ns['TOKENS'].labels(direction='input', **P).value
out = ns['TOKENS'].labels(direction='output', **P).value
check(inp == 1000 and out == 500, 'tokens are counted by direction', 'in=%r out=%r' % (inp, out))
cost = ns['COST'].labels(app='admin', **P).value
check(abs(cost - 0.0035) < 1e-12, '1000 input at $1/M plus 500 output at $5/M costs $0.0035', 'cost=%r' % cost)

ns['record_call']('provider-a', 'model-a', 'ask_the_blog', now - 3.0, now - 2.6, 200, 100)
tt = ns['TIME_TO_FIRST_TOKEN'].labels(**P).obs
cost2 = ns['COST'].labels(app='ask_the_blog', **P).value
check(len(tt) == 1 and abs(tt[0] - 0.4) < 1e-9 and abs(cost2 - 0.0007) < 1e-12,
      'a streamed call records time to first token (0.4 s) and cost is tagged to its own app ($0.0007)',
      'ttft=%r cost=%r' % (tt, cost2))

try:
    ns['record_call']('provider-b', 'model-b', 'admin', time.monotonic(), None, 1, 1)
    check(False, 'a model without a configured price raises KeyError', 'no exception')
except KeyError:
    check(True, 'a model without a configured price raises KeyError')
except Exception as e:
    check(False, 'a model without a configured price raises KeyError', repr(e))

print('failures:', fails)
sys.exit(1 if fails else 0)
