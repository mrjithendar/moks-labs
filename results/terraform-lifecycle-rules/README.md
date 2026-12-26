# Terraform: what prevent\_destroy, create\_before\_destroy and ignore\_changes do

**22 checks passed** in run 3.

| | |
| --- | --- |
| Article | [Terraform lifecycle rules I rely on: prevent\_destroy, create\_before\_destroy and ignore\_changes](https://jithendar.com/blog/terraform-lifecycle-rules-i-rely-on-prevent-destroy-create-before-destroy-and) |
| Test | [its files, as they ran](https://github.com/mrjithendar/moks-labs/tree/f7d708fa16ed/terraform-lifecycle-rules) |
| Finished | 2026-12-25 02:15:41 UTC |
| Ran on | Ubuntu 24.04 |
| Took | 28.0 s |
| Tools | python3 3.12.3 |

## Command and output

```text
$ python3 test.py
Terraform v1.16.6

prevent_destroy
ok      article  a change that forces a replacement fails the plan with an error
        The error text of this version:
        | Error: Instance cannot be destroyed
        | 
        |   on main.tf line 4:
        |    4: resource "terraform_data" "archive" {
        | 
        | Resource terraform_data.archive has lifecycle.prevent_destroy set, but the
        | plan calls for this resource to be destroyed. To avoid this error and
        | continue with the plan, either disable lifecycle.prevent_destroy or reduce
        | the scope of the plan using the -target option.
ok      open     plan -out still writes a file after that error, but apply refuses it: Cannot apply incomplete plan
ok      article  terraform destroy fails while the rule is set
ok      open     it destroys nothing at all then, the unprotected resource beside it included
ok      article  with the whole resource block removed, the plan destroys the object, without an error
ok      article  and apply does it, although prevent_destroy was set until then
ok      article  prevent_destroy = var.keep is refused: Variables not allowed
ok      article  create_before_destroy = var.keep is refused: Variables not allowed

create_before_destroy
ok      article  the rule on A is also recorded in the state for B, whose block doesn't have it
ok      open     the article's pair as written can't show the rule: a new input is an update in place, so nothing is replaced
ok      article  with the rule, both are created before anything is destroyed
ok      article  without it, both are destroyed first
        The plan's symbol with the rule, and the order of apply:
        | +/- create replacement and then destroy
        | terraform_data.b: Creating
        | terraform_data.a: Creating
        | terraform_data.a: Destroying
        | terraform_data.b: Destroying
        The plan's symbol without the rule, and the order of apply:
        | -/+ destroy and then create replacement
        | terraform_data.a: Destroying
        | terraform_data.b: Destroying
        | terraform_data.b: Creating
        | terraform_data.a: Creating
ok      article  an object with a unique name (here a folder) collides: the new one can't be made while the old one holds the name
ok      open     after the collision the state holds both, the new one as tainted and the old one as deposed
ok      open     a new name for the new object ends the collision and clears both leftovers
ok      article  a destroy-time provisioner doesn't run in a replacement with the rule, and runs without it
ok      open     in a plain terraform destroy it runs with the rule too

ignore_changes
ok      article  a change to an ignored map key doesn't show, and with all not even one that would replace the object
ok      article  a change to another key of the same map does
ok      article  all doesn't keep Terraform from destroying the object
ok      article  a meta-argument such as count can't be ignored

State
ok      article  prevent_destroy and ignore_changes are not in the state file

Every check matches
Not tested: AWS or any other provider, names that collide there, and drift that somebody makes in the real object.
```

The test covers what its output lists. Addresses and names of machines are left out of the output.
