import sys
from decimal import Decimal as D, ROUND_HALF_UP

print('python', sys.version.split()[0])
fails = 0

def r2(x):
    return x.quantize(D('0.01'), rounding=ROUND_HALF_UP)

def check(desc, got, want):
    global fails
    if got == want:
        print('ok', desc)
    else:
        fails += 1
        print('NOT OK', desc, '| computed', got, '| article says', want)

RATE = D('1.0695')
# name, vcpu, gb, list price, currency, euros, per vcpu, per gb  (copied from article table)
rows = [
 ('Contabo VPS 6', 6, 12, '7.06', 'EUR', '7.06', '1.18', '0.59'),
 ('Contabo VPS 4', 4, 8, '5.76', 'EUR', '5.76', '1.44', '0.72'),
 ('Contabo VPS 8', 8, 24, '12.70', 'EUR', '12.70', '1.59', '0.53'),
 ('OVH VPS-3', 6, 12, '12.32', 'USD', '11.52', '1.92', '0.96'),
 ('OVH VPS-2', 4, 8, '8.50', 'USD', '7.95', '1.99', '0.99'),
 ('Hetzner CX43', 8, 16, '16.49', 'EUR', '16.49', '2.06', '1.03'),
 ('Hetzner CX33', 4, 8, '8.99', 'EUR', '8.99', '2.25', '1.12'),
 ('Hetzner CAX31', 8, 16, '21.49', 'EUR', '21.49', '2.69', '1.34'),
 ('Hetzner CAX21', 4, 8, '10.99', 'EUR', '10.99', '2.75', '1.37'),
 ('Hetzner CPX42', 8, 16, '59.49', 'EUR', '59.49', '7.44', '3.72'),
 ('Hetzner CPX32', 4, 8, '30.49', 'EUR', '30.49', '7.62', '3.81'),
 ('Vultr 4c8gb', 4, 8, '40.00', 'USD', '37.40', '9.35', '4.68'),
 ('DO Basic', 4, 8, '48.00', 'USD', '44.88', '11.22', '5.61'),
 ('Vultr 6c16gb', 6, 16, '80.00', 'USD', '74.80', '12.47', '4.68'),
 ('OVH b3-16', 4, 16, '74.96', 'USD', '70.09', '17.52', '4.38'),
 ('Lightsail 2Xlarge', 8, 32, '164.00', 'USD', '153.34', '19.17', '4.79'),
 ('Lightsail Xlarge', 4, 16, '84.00', 'USD', '78.54', '19.64', '4.91'),
 ('EC2 c7g.xlarge', 4, 8, '120.38', 'USD', '112.55', '28.14', '14.07'),
 ('EC2 c7i.xlarge', 4, 8, '148.70', 'USD', '139.04', '34.76', '17.38'),
]
# The article says EC2 is hourly rate x 730 hours, so the dollar monthly figure is
# the unrounded hourly product (120.377 and 148.701); the euro price is converted from that.
exact_usd = {
    'EC2 c7g.xlarge': D('0.1649') * 730,
    'EC2 c7i.xlarge': D('0.2037') * 730,
}
for n, v, g, p, cur, eur, pv, pg in rows:
    p, eur = D(p), D(eur)
    if cur == 'USD':
        src = exact_usd.get(n, p)
        check(n + ': USD price converts to stated euros', r2(src / RATE), eur)
    check(n + ': euro price / vCPU', r2(eur / v), D(pv))
    check(n + ': euro price / GB', r2(eur / g), D(pg))

vals = [D(r[6]) for r in rows]
check('table is sorted by euro per vCPU ascending', vals, sorted(vals))
check('lowest euro per vCPU is 1.18', min(vals), D('1.18'))
hz = [D(r[6]) for r in rows if r[0].startswith('Hetzner CX') or r[0].startswith('Hetzner CAX')]
check('Hetzner CX/CAX range 2.06 to 2.75', (min(hz), max(hz)), (D('2.06'), D('2.75')))
cpx = [D(r[6]) for r in rows if 'CPX' in r[0]]
check('Hetzner CPX range 7.44 to 7.62', (min(cpx), max(cpx)), (D('7.44'), D('7.62')))

# hourly rates
check('EC2 c7g 0.1649 * 730', r2(D('0.1649') * 730), D('120.38'))
check('EC2 c7i 0.2037 * 730', r2(D('0.2037') * 730), D('148.70'))
check('EKS standard 0.10 * 730', r2(D('0.10') * 730), D('73.00'))
check('EKS extended 0.60 * 730', r2(D('0.60') * 730), D('438.00'))
check('OVH Standard 0.099 * 730', r2(D('0.099') * 730), D('72.27'))
check('EKS $73 is about $73 a month; $438 about $438', (r2(D('73')), r2(D('438'))), (D('73.00'), D('438.00')))

# ratios in key statistics: euro price per vCPU, unrounded, against Contabo's lowest
low = D('7.06') / 6
ratio_g = (D('112.55') / 4) / low
ratio_x = (D('139.04') / 4) / low
print('ratios', round(ratio_g, 2), round(ratio_x, 2))
check('Graviton about 24 times Contabo lowest', round(ratio_g), 24)
check('x86 about 30 times Contabo lowest', round(ratio_x), 30)

# worked example
check('worked example vCPU total', 4 + 3 * 6, 22)
check('worked example GB total', 8 + 3 * 12, 44)
con = D('5.76') + 3 * D('7.06') + 4 * D('2.73')
check('Contabo setup total', r2(con), D('37.86'))
ovh = D('8.50') + 3 * D('12.32')
check('OVH setup total USD', r2(ovh), D('45.46'))
check('OVH setup total in euros', r2(ovh / RATE), D('42.51'))
eks_eur = r2(D('73.00') / RATE)
check('EKS 73 USD in euros', eks_eur, D('68.26'))
check('EKS alone is 1.8 times Contabo setup', round(eks_eur / con, 1), D('1.8'))

print('FAILED' if fails else 'ALL OK', fails)
sys.exit(1 if fails else 0)
