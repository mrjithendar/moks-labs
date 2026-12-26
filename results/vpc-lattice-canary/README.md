# VPC Lattice canary: header rule, weights and rollback, on AWS's own emulator

**12 checks passed** in run 5.

| | |
| --- | --- |
| Article | [Canary Deployments on EKS: When VPC Lattice Is Enough and When I'd Keep a Gateway or Mesh](https://jithendar.com/blog/canary-deployments-on-eks-when-vpc-lattice-is-enough-and-when-i-d-keep-a-gateway) |
| Test | [its files, as they ran](https://github.com/mrjithendar/moks-labs/tree/980ce7b821d8/vpc-lattice-canary) |
| Finished | 2026-12-25 00:38:43 UTC |
| Ran on | Ubuntu 24.04 |
| Took | 86.0 s |
| Tools | python3 3.12.3 |

## Command and output

```text
$ python3 test.py
AWS's emulator, version: 1.0.985, on this machine. No AWS account: this shows what the commands do, not what AWS does.

ok      setup    with the default rule alone, stable answers

Testers by header
ok      article  x-canary: true goes to the canary, ahead of the split
ok      article  the header's name and value match in any case
ok      article  x-canary: false does not

Weights and rollback
        100 requests at 90/10:
        | {'checkout-stable': 100}
        the emulator sends every request to the heavier group, so this run says nothing about how AWS splits 90/10
ok      article  update-rule changes the weights of a rule that is not the default
ok      open     the path prefix / covers every request tried
        tried:
        | /
        | /cart
        | /cart/items?id=1
        | /Cart/
        | POST /cart
ok      article  weight 0 for the canary sends everyone else to stable
ok      article  testers stay on the canary until the header rule changes too
ok      article  a weight above 999 is refused
        the refusal:
        | An error occurred (ValidationException) when calling the UpdateRule operation: 1 validation error detected: Value '1000' at 'action.forward.targetGroups.1.member.weight' failed to satisfy constraint: Member must have value less than or equal to 999

The default rule and fixed responses
ok      article  update-rule can't change the default rule
        the refusal:
        | An error occurred (ValidationException) when calling the UpdateRule operation: You can't modify a default listener rule. To modify a default listener rule, use UpdateListener.
ok      article  it can't be deleted
        not checked: this version of the emulator has no update-listener, the command for the default rule's action
        | An error occurred (NotImplemented) when calling the UpdateListener operation: operation UpdateListener is scaffolded but not implemented in this emulator
ok      article  a fixed response takes 404 and 500 only

Not shown here: a real split, how fast a change reaches clients, the Gateway API controller, Istio or Kong.

Every check is as expected.
```

The test covers what its output lists. Addresses and names of machines are left out of the output.
