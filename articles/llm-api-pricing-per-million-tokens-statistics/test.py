import sys
from fractions import Fraction as F

print('python', sys.version.split()[0])

# Price table copied from the article (rows only).
TABLE = '''
| Anthropic | Claude Fable 5.2 | $8.00 | $0.20 | $40.00 | 26 Dec 2026 |
| Anthropic | Claude Opus 5.6 | $4.00 | $0.20 | $20.00 | 26 Dec 2026 |
| Anthropic | Claude Sonnet 5.6 | $2.00 | $0.10 | $10.00 | 26 Dec 2026 |
| Anthropic | Claude Haiku 5.5, prompts up to 100,000 tokens | $0.10 | $0.01 | $0.50 | 26 Dec 2026 |
| Anthropic | Claude Haiku 5.5, prompts over 100,000 tokens | $0.50 | $0.05 | $2.50 | 26 Dec 2026 |
| OpenAI | gpt-6.3-astra | $8.00 | $0.40 | $40.00 | 25 Dec 2026 |
| OpenAI | gpt-6.2-sol | $2.00 | $0.10 | $10.00 | 25 Dec 2026 |
| OpenAI | gpt-6.1-terra | $1.00 | $0.05 | $5.00 | 25 Dec 2026 |
| OpenAI | gpt-6-luna | $0.10 | $0.01 | $0.50 | 25 Dec 2026 |
| Google | Gemini Carbon (gemini-4-carbon) | $4.00 | $0.20 | $20.00 | 26 Dec 2026 |
| Google | Gemini Neon (gemini-4-neon) | $3.00 | $0.15 | $15.00 | 26 Dec 2026 |
| Google | Gemini Hydrogen (gemini-4-hydrogen) | $1.50 | $0.075 | $7.50 | 26 Dec 2026 |
| Google | Gemini 3.8 Flash, through 31 December 2026 | $0.75 | $0.075 | $3.75 | 26 Dec 2026 |
| Google | Gemini 3.8 Flash, from 1 January 2027 | $1.50 | $0.15 | $7.50 | 26 Dec 2026 |
| Google | Gemini 3.5 Flash-Lite | $0.30 | $0.03 | $2.50 | 26 Dec 2026 |
| Mistral | Mistral Large 4 | $0.70 | $0.07 | $2.10 | 25 Dec 2026 |
| Mistral | Mistral 5 Flash | $0.21 | $0.025 | $0.60 | 25 Dec 2026 |
| Mistral | Mistral 5 Nano | $0.105 | $0.0125 | $0.30 | 25 Dec 2026 |
| Mistral | Mistral Small 4 | $0.15 | not listed | $0.60 | 25 Dec 2026 |
| Mistral | Ministral 3 (3B) | $0.10 | not listed | $0.10 | 25 Dec 2026 |
| DeepSeek | deepseek-v4-pro, peak | $1.32 | $0.044 | $3.96 | 25 Dec 2026 |
| DeepSeek | deepseek-v4-pro, off-peak | $0.66 | $0.022 | $1.98 | 25 Dec 2026 |
| DeepSeek | deepseek-flash, peak | $0.30 | $0.006 | $1.20 | 25 Dec 2026 |
| DeepSeek | deepseek-flash, off-peak | $0.15 | $0.003 | $0.60 | 25 Dec 2026 |
| xAI | grok-4.7, prompts under 200,000 tokens | $2.00 | $0.50 | $6.00 | 25 Dec 2026 |
| xAI | grok-4.3, prompts under 200,000 tokens | $1.25 | $0.20 | $2.50 | 25 Dec 2026 |
'''

# Cost-per-request table from the article: (model row name, per request, per 1,000 requests)
COSTS = [
    ('Ministral 3 (3B)', '0.00025', '0.25'),
    ('Mistral 5 Nano', '0.00036', '0.36'),
    ('Claude Haiku 5.5, prompts up to 100,000 tokens', '0.00045', '0.45'),
    ('gpt-6-luna', '0.00045', '0.45'),
    ('deepseek-flash, off-peak', '0.0006', '0.60'),
    ('Gemini 3.5 Flash-Lite', '0.00185', '1.85'),
    ('gpt-6.1-terra', '0.0045', '4.50'),
    ('Gemini Hydrogen (gemini-4-hydrogen)', '0.00675', '6.75'),
    ('grok-4.7, prompts under 200,000 tokens', '0.007', '7.00'),
    ('Claude Sonnet 5.6', '0.009', '9.00'),
    ('gpt-6.2-sol', '0.009', '9.00'),
    ('Claude Opus 5.6', '0.018', '18.00'),
    ('Gemini Carbon (gemini-4-carbon)', '0.018', '18.00'),
    ('Claude Fable 5.2', '0.036', '36.00'),
    ('gpt-6.3-astra', '0.036', '36.00'),
]

# Discounts table cells copied from the article.
BATCH = {
    'Anthropic': '50% off input and output',
    'OpenAI': 'half the standard rates',
    'Google': 'half the standard rates',
    'xAI': '20% off all token types on the Grok models listed here',
}
LONG = {
    'Anthropic': 'Haiku 5.5 costs more above 100,000 tokens',
    'OpenAI': 'above 272,000 input tokens the whole request costs more',
    'Google': 'Gemini 3.1 Pro Preview rises from $2 to $4 in and from $12 to $18 out above 200,000 tokens',
    'xAI': 'from 200,000 prompt tokens, every token in the request costs twice as much',
}

def price(s):
    return F(s[1:]) if s.startswith('$') else None

rows = {}
for line in TABLE.strip().splitlines():
    c = [x.strip() for x in line.strip().strip('|').split('|')]
    rows[c[1]] = dict(prov=c[0], inp=price(c[2]), cache=price(c[3]), out=price(c[4]))

fails = []
def check(ok, text, detail=''):
    print(('ok' if ok else 'NOT OK') + ': ' + text + ('' if ok else ' -> ' + detail))
    if not ok:
        fails.append(text)

# 1. six providers
provs = sorted(set(r['prov'] for r in rows.values()))
check(len(provs) == 6, 'the table covers six providers', str(provs))

# 2. request costs
prev = None
ordered = True
for name, per, per1000 in COSTS:
    r = rows[name]
    calc = (2000 * r['inp'] + 500 * r['out']) / 1000000
    check(calc == F(per), 'request cost of ' + name + ' is $' + per, 'computed ' + str(float(calc)))
    check(calc * 1000 == F(per1000), 'cost per 1,000 requests of ' + name + ' is $' + per1000, 'computed ' + str(float(calc * 1000)))
    if prev is not None and calc < prev:
        ordered = False
    prev = calc
check(ordered, 'cost-per-request table is sorted from cheapest to most expensive')

# 3. cheapest at Anthropic and OpenAI
for prov, model in (('Anthropic', 'Claude Haiku 5.5, prompts up to 100,000 tokens'), ('OpenAI', 'gpt-6-luna')):
    pr = [r for r in rows.values() if r['prov'] == prov]
    mi = min(r['inp'] for r in pr)
    mo = min(r['out'] for r in pr)
    check(mi == F('0.10') and mo == F('0.50') and rows[model]['inp'] == mi and rows[model]['out'] == mo,
          prov + ' cheapest model (' + model + ') costs $0.10 in and $0.50 out', 'min in %s, min out %s' % (float(mi), float(mo)))
h = rows['Claude Haiku 5.5, prompts up to 100,000 tokens']; l = rows['gpt-6-luna']
check((h['inp'], h['out']) == (l['inp'], l['out']), 'Haiku 5.5 and gpt-6-luna cost exactly the same in and out')

# 4. top output rate
top = max(r['out'] for r in rows.values())
topm = sorted(m for m, r in rows.items() if r['out'] == top)
check(top == 40 and topm == ['Claude Fable 5.2', 'gpt-6.3-astra'], '$40 is the top output rate, charged by Fable 5.2 and gpt-6.3-astra', str(float(top)) + ' ' + str(topm))
go = max(r['out'] for r in rows.values() if r['prov'] == 'Google')
check(go == 20 and rows['Gemini Carbon (gemini-4-carbon)']['out'] == 20, 'Google most expensive text model Gemini Carbon costs $20 output', str(float(go)))

# 5. Gemini 3.8 Flash doubling
a = rows['Gemini 3.8 Flash, through 31 December 2026']; b = rows['Gemini 3.8 Flash, from 1 January 2027']
check((a['inp'], a['out']) == (F('0.75'), F('3.75')) and (b['inp'], b['out']) == (F('1.5'), F('7.5')) and b['inp'] == 2 * a['inp'] and b['out'] == 2 * a['out'],
      'Gemini 3.8 Flash doubles from $0.75/$3.75 to $1.50/$7.50')

# 6. DeepSeek off-peak half
for m in ('deepseek-v4-pro', 'deepseek-flash'):
    pk = rows[m + ', peak']; op = rows[m + ', off-peak']
    check(2 * op['inp'] == pk['inp'] and 2 * op['out'] == pk['out'], m + ' off-peak input and output are half of peak', 'peak %s/%s off %s/%s' % (float(pk['inp']), float(pk['out']), float(op['inp']), float(op['out'])))
fo = rows['deepseek-flash, off-peak']; fp = rows['deepseek-flash, peak']
check((fo['inp'], fo['out'], fp['inp'], fp['out']) == (F('0.15'), F('0.60'), F('0.30'), F('1.20')), 'deepseek-flash is $0.15/$0.60 off-peak and $0.30/$1.20 at peak')

# 7. cached input ratio
ratios = [(r['cache'] / r['inp'], m) for m, r in rows.items() if r['cache'] is not None]
lo = min(ratios); hi = max(ratios)
check(lo[0] == F(2, 100) and lo[1].startswith('deepseek-flash'), 'lowest cached/input ratio is 2% at deepseek-flash', str(float(lo[0])) + ' ' + lo[1])
check(hi[0] == F(25, 100) and hi[1].startswith('grok-4.7'), 'highest cached/input ratio is 25% at grok-4.7', str(float(hi[0])) + ' ' + hi[1])
check(rows['deepseek-flash, peak']['cache'] == F('0.006') and rows['deepseek-flash, peak']['inp'] == F('0.30') and rows['grok-4.7, prompts under 200,000 tokens']['cache'] == F('0.5') and rows['grok-4.7, prompts under 200,000 tokens']['inp'] == 2,
      'cached vs normal prices quoted ($0.006 vs $0.30, $0.50 vs $2) match the table')

# 8. batch and long-prompt claims
check(all(('50%' in BATCH[p] or 'half' in BATCH[p]) for p in ('Anthropic', 'OpenAI', 'Google')) and '20%' in BATCH['xAI'], 'batch halves at Anthropic, OpenAI, Google and takes 20% off at xAI')
check('272,000' in LONG['OpenAI'] and '200,000' in LONG['xAI'] and '100,000' in LONG['Anthropic'] and '200,000' in LONG['Google'] and 'Gemini 3.1 Pro Preview' in LONG['Google'],
      'long-prompt thresholds match the discounts table (OpenAI 272,000, xAI 200,000, Haiku 100,000, Gemini 3.1 Pro 200,000)')
hs = rows['Claude Haiku 5.5, prompts up to 100,000 tokens']; hl = rows['Claude Haiku 5.5, prompts over 100,000 tokens']
check(hl['inp'] > hs['inp'] and hl['out'] > hs['out'], 'Haiku 5.5 costs more above 100,000 tokens')

print()
print('failed: %d' % len(fails))
sys.exit(1 if fails else 0)
