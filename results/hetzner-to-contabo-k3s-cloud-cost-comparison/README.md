# k3s hosting cost table: sums, EUR conversion, ratios and size claims

**36 checks passed** in run 1.

| | |
| --- | --- |
| Article | [What My k3s Cluster Costs at Contabo, Hetzner, AWS and Others, and What the Move Taught Me](https://jithendar.com/blog/hetzner-to-contabo-k3s-cloud-cost-comparison) |
| Test | [its files, as they ran](https://github.com/mrjithendar/moks-labs/tree/0814bf3d8b5e/articles/hetzner-to-contabo-k3s-cloud-cost-comparison) |
| Finished | 2026-12-26 06:53:30 UTC |
| Ran on | Ubuntu 24.04 |
| Took | 1.0 s |
| Tools | python3 3.12.3 |

## Command and output

```text
$ python3 test.py
python 3.12.3
ok ROWS: Contabo 24-month rate is 33.32 EUR
ok ROWS: Hetzner mk4 is 46.95 EUR
ok Contabo higher rate 5.50 + 3x7.50 + 4x2.73 is 38.92
ok Contabo 24-month: monthly price in euros is 33.32
ok Contabo 24-month: ratio to Contabo is 1.0
ok Contabo higher: monthly price in euros is 38.92
ok Contabo higher: ratio to Contabo is 1.2
ok Hetzner mk4: monthly price in euros is 46.95
ok Hetzner mk4: ratio to Contabo is 1.4
ok Hetzner CX: monthly price in euros is 58.46
ok Hetzner CX: ratio to Contabo is 1.8
ok Hetzner CAX: monthly price in euros is 75.46
ok Hetzner CAX: ratio to Contabo is 2.3
ok Hetzner CPX: monthly price in euros is 208.96
ok Hetzner CPX: ratio to Contabo is 6.3
ok Vultr: monthly price in euros is 255.54
ok Vultr: ratio to Contabo is 7.7
ok DigitalOcean: monthly price in euros is 306.65
ok DigitalOcean: ratio to Contabo is 9.2
ok Lightsail: monthly price in euros is 525.69
ok Lightsail: ratio to Contabo is 15.8
ok EC2 Graviton: monthly price in euros is 817.12
ok EC2 Graviton: ratio to Contabo is 24.5
ok EC2 x86: monthly price in euros is 998.07
ok EC2 x86: ratio to Contabo is 30.0
ok Hetzner cheap lines are within about two times Contabo
ok The orderable Hetzner line costs six times as much
ok Vultr and DigitalOcean cost eight to nine times as much
ok AWS costs 16 to 30 times as much
ok Contabo plans show the same 1.25 ratio between the two prices
ok Private network for four servers costs 10.92 EUR
ok Private network is 28 % of the bill at the higher rate
ok Contabo cluster has 22 vCPU and 44 GB
ok mk4 has 14 vCPU and 28 GB (CAX11 = 2/4, CAX21 = 4/8)
ok Contabo gives half as much again in CPU and memory
ok Contabo costs less than mk4 at both rates
failures: 0
```

The test covers what its output lists. Addresses and names of machines are left out of the output.
