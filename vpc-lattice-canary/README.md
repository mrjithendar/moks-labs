# VPC Lattice canary

Builds a canary from VPC Lattice listener rules on [AWS's own emulator](https://github.com/aws/aws-emulator) and sends it
requests: testers by header, a rollback by weight, the default rule, and fixed responses. Two small functions stand in for the
stable and the canary version, and each answers with its own name.

The emulator is not AWS. For a weighted rule it sends **every** request to the heavier group, so this lab can't show a 90/10
split. Version 1.0.985 has no `update-listener` either, so changing the default rule's action isn't checked, only that
`update-rule` refuses it. **Not** tested: how fast a change reaches clients, the AWS Gateway API Controller, Istio, Kong,
metrics and cost.

There is no AWS account, and every request goes to 127.0.0.1. The emulator's usage reports to AWS are off.

Run it with `python3 test.py`. It needs `aws` (version 2) and `aws-emulator`, and takes about a minute.
