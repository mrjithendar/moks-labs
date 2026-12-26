# Check the arithmetic in the Kubernetes hosting cost per vCPU and GB article

Compares the commands and code of one article with what it says about them:

- Each € per vCPU and € per GB figure equals the euro monthly price divided by vCPUs or GB
- Dollar prices convert to the stated euro prices at 1 EUR = 1.0695 USD
- The table is sorted by € per vCPU and the lowest value is 1.18
- Hetzner CX/CAX range is 2.06 to 2.75 and CPX range is 7.44 to 7.62 per vCPU
- EC2 monthly prices equal hourly rate times 730 hours
- EKS and OVHcloud control plane monthly prices equal hourly price times 730
- The worked example totals 22 vCPU, 44 GB, €37.86 for Contabo and $45.46 (€42.51) for OVHcloud
- EKS control plane alone costs 1.8 times the Contabo setup
- EC2 per vCPU prices are about 24 to 30 times Contabo's lowest price

The files beside this one are all it runs.

Run it with `python3 test.py`. It takes about 1 minute.
