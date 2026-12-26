import sys
from decimal import Decimal as D, ROUND_HALF_UP

print('python', sys.version.split()[0])
bad = 0


def chk(ok, msg, seen=''):
    global bad
    if ok:
        print('ok', msg)
    else:
        bad += 1
        print('NOT OK', msg, '| seen:', seen)


def r(x, n):
    return D(str(x)).quantize(D(1).scaleb(-n), ROUND_HALF_UP)


# Code copied from the article; the article shows only the start of the list, so it is closed here with a bracket.
SNIP = r'''ROWS = [
    ("contabo-24", "Contabo, 24-month rate", "EUR", 4.40 + 3 * 6.00 + 4 * 2.73,
     "Cloud VPS 4 + 3 × Cloud VPS 6, private network", "the rate contabo.com shows, with your country's tax"),
    ("mk4", "Hetzner mk4 today (smaller)", "EUR", 6.49 + 3 * 10.99 + 7.49,
     "CAX11 + 3 × CAX21 + load balancer LB11", "14 vCPU and 28 GB, not the same size"),
'''
ns = {}
exec(SNIP + ']\n', ns)
rows = {x[0]: x for x in ns['ROWS']}
c24 = r(rows['contabo-24'][3], 2)
mk4 = r(rows['mk4'][3], 2)
chk(c24 == D('33.32'), 'ROWS: Contabo 24-month rate is 33.32 EUR', c24)
chk(mk4 == D('46.95'), 'ROWS: Hetzner mk4 is 46.95 EUR', mk4)

higher = r(5.50 + 3 * 7.50 + 4 * 2.73, 2)
chk(higher == D('38.92'), 'Contabo higher rate 5.50 + 3x7.50 + 4x2.73 is 38.92', higher)

RATE = D('1.0957')
BASE = D('33.32')
# (name, monthly price, currency, euros stated, ratio stated)
T = [
    ('Contabo 24-month', '33.32', 'EUR', '33.32', '1.0'),
    ('Contabo higher', '38.92', 'EUR', '38.92', '1.2'),
    ('Hetzner mk4', '46.95', 'EUR', '46.95', '1.4'),
    ('Hetzner CX', '58.46', 'EUR', '58.46', '1.8'),
    ('Hetzner CAX', '75.46', 'EUR', '75.46', '2.3'),
    ('Hetzner CPX', '208.96', 'EUR', '208.96', '6.3'),
    ('Vultr', '280.00', 'USD', '255.54', '7.7'),
    ('DigitalOcean', '336.00', 'USD', '306.65', '9.2'),
    ('Lightsail', '576.00', 'USD', '525.69', '15.8'),
    ('EC2 Graviton', '895.32', 'USD', '817.12', '24.5'),
    ('EC2 x86', '1093.59', 'USD', '998.07', '30.0'),
]
ratios = {}
for name, m, cur, eur, ratio in T:
    m = D(m)
    e = r(m / RATE, 2) if cur == 'USD' else m
    chk(e == D(eur), name + ': monthly price in euros is ' + eur, e)
    q = r(D(eur) / BASE, 1)
    ratios[name] = D(eur) / BASE
    chk(q == D(ratio), name + ': ratio to Contabo is ' + ratio, q)

chk(D('1.5') < ratios['Hetzner CX'] < D('2.5') and D('1.5') < ratios['Hetzner CAX'] < D('2.5'),
    'Hetzner cheap lines are within about two times Contabo', (ratios['Hetzner CX'], ratios['Hetzner CAX']))
chk(r(ratios['Hetzner CPX'], 0) == 6, 'The orderable Hetzner line costs six times as much', ratios['Hetzner CPX'])
chk(r(ratios['Vultr'], 0) == 8 and r(ratios['DigitalOcean'], 0) == 9,
    'Vultr and DigitalOcean cost eight to nine times as much', (ratios['Vultr'], ratios['DigitalOcean']))
chk(r(ratios['Lightsail'], 0) == 16 and r(ratios['EC2 x86'], 0) == 30,
    'AWS costs 16 to 30 times as much', (ratios['Lightsail'], ratios['EC2 x86']))

plans = [(D('5.50'), D('4.40')), (D('7.50'), D('6.00')), (D('14.00'), D('11.20'))]
chk(all(a / b == D('1.25') for a, b in plans), 'Contabo plans show the same 1.25 ratio between the two prices',
    [a / b for a, b in plans])

net = 4 * D('2.73')
share = net / D('38.92') * 100
chk(net == D('10.92'), 'Private network for four servers costs 10.92 EUR', net)
chk(r(share, 0) == 28, 'Private network is 28 % of the bill at the higher rate', share)

cv = 4 + 3 * 6
cg = 8 + 3 * 12
mv = 2 + 3 * 4
mg = 4 + 3 * 8
chk((cv, cg) == (22, 44), 'Contabo cluster has 22 vCPU and 44 GB', (cv, cg))
chk((mv, mg) == (14, 28), 'mk4 has 14 vCPU and 28 GB (CAX11 = 2/4, CAX21 = 4/8)', (mv, mg))
chk(cv / mv >= 1.5 and cg / mg >= 1.5, 'Contabo gives half as much again in CPU and memory', (cv / mv, cg / mg))
chk(c24 < mk4 and higher < mk4, 'Contabo costs less than mk4 at both rates', (c24, higher, mk4))

print('failures:', bad)
sys.exit(1 if bad else 0)
