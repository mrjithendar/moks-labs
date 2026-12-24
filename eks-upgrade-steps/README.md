# EKS upgrade steps

Runs the AWS CLI commands of an EKS upgrade against [AWS's own emulator](https://github.com/aws/aws-emulator): one minor
version, two at once, a managed node group that lags, insights, an add-on, and the rollback. It prints AWS CLI errors as the
emulator words them.

The emulator is not AWS. This shows that the commands and their options work and what they answer. **Not** tested: downtime,
draining, PodDisruptionBudgets, real nodes, Karpenter, AWS's own checks before a rollback (the 7-day window, the version a
cluster was created at), and how long an update takes.

There is no AWS account, and every request goes to 127.0.0.1. The emulator's usage reports to AWS are off.

Run it with `python3 test.py`. It needs `aws` (version 2) and `aws-emulator`, and takes about a minute.
