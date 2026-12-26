# Check the arithmetic in the Kubernetes hosting cost per vCPU and GB article

**67 checks passed** in run 2.

| | |
| --- | --- |
| Article | [Kubernetes Hosting Cost in 2026: Price per vCPU and per GB Compared](https://jithendar.com/blog/kubernetes-hosting-cost-per-vcpu-statistics) |
| Test | [its files, as they ran](https://github.com/mrjithendar/moks-labs/tree/cc2b380db99f/articles/kubernetes-hosting-cost-per-vcpu-statistics) |
| Finished | 2026-12-26 07:12:58 UTC |
| Ran on | Ubuntu 24.04 |
| Took | 1.0 s |
| Tools | python3 3.12.3 |

## Command and output

```text
$ python3 test.py
python 3.12.3
ok Contabo VPS 6: euro price / vCPU
ok Contabo VPS 6: euro price / GB
ok Contabo VPS 4: euro price / vCPU
ok Contabo VPS 4: euro price / GB
ok Contabo VPS 8: euro price / vCPU
ok Contabo VPS 8: euro price / GB
ok OVH VPS-3: USD price converts to stated euros
ok OVH VPS-3: euro price / vCPU
ok OVH VPS-3: euro price / GB
ok OVH VPS-2: USD price converts to stated euros
ok OVH VPS-2: euro price / vCPU
ok OVH VPS-2: euro price / GB
ok Hetzner CX43: euro price / vCPU
ok Hetzner CX43: euro price / GB
ok Hetzner CX33: euro price / vCPU
ok Hetzner CX33: euro price / GB
ok Hetzner CAX31: euro price / vCPU
ok Hetzner CAX31: euro price / GB
ok Hetzner CAX21: euro price / vCPU
ok Hetzner CAX21: euro price / GB
ok Hetzner CPX42: euro price / vCPU
ok Hetzner CPX42: euro price / GB
ok Hetzner CPX32: euro price / vCPU
ok Hetzner CPX32: euro price / GB
ok Vultr 4c8gb: USD price converts to stated euros
ok Vultr 4c8gb: euro price / vCPU
ok Vultr 4c8gb: euro price / GB
ok DO Basic: USD price converts to stated euros
ok DO Basic: euro price / vCPU
ok DO Basic: euro price / GB
ok Vultr 6c16gb: USD price converts to stated euros
ok Vultr 6c16gb: euro price / vCPU
ok Vultr 6c16gb: euro price / GB
ok OVH b3-16: USD price converts to stated euros
ok OVH b3-16: euro price / vCPU
ok OVH b3-16: euro price / GB
ok Lightsail 2Xlarge: USD price converts to stated euros
ok Lightsail 2Xlarge: euro price / vCPU
ok Lightsail 2Xlarge: euro price / GB
ok Lightsail Xlarge: USD price converts to stated euros
ok Lightsail Xlarge: euro price / vCPU
ok Lightsail Xlarge: euro price / GB
ok EC2 c7g.xlarge: USD price converts to stated euros
ok EC2 c7g.xlarge: euro price / vCPU
ok EC2 c7g.xlarge: euro price / GB
ok EC2 c7i.xlarge: USD price converts to stated euros
ok EC2 c7i.xlarge: euro price / vCPU
ok EC2 c7i.xlarge: euro price / GB
ok table is sorted by euro per vCPU ascending
ok lowest euro per vCPU is 1.18
ok Hetzner CX/CAX range 2.06 to 2.75
ok Hetzner CPX range 7.44 to 7.62
ok EC2 c7g 0.1649 * 730
ok EC2 c7i 0.2037 * 730
ok EKS standard 0.10 * 730
ok EKS extended 0.60 * 730
ok OVH Standard 0.099 * 730
ok EKS $73 is about $73 a month; $438 about $438
ratios 23.91 29.54
ok Graviton about 24 times Contabo lowest
ok x86 about 30 times Contabo lowest
ok worked example vCPU total
ok worked example GB total
ok Contabo setup total
ok OVH setup total USD
ok OVH setup total in euros
ok EKS 73 USD in euros
ok EKS alone is 1.8 times Contabo setup
ALL OK 0
```

The test covers what its output lists. Addresses and names of machines are left out of the output.
