# Terraform practice project: variables, validation, precedence, for\_each, moved, removed and stale plans

**57 checks passed** in run 1.

| | |
| --- | --- |
| Article | [Learning Terraform Through a Real Project: How I Manage Infrastructure in My tools Repository](https://jithendar.com/blog/learning-terraform-real-project-tools-repository) |
| Test | [its files, as they ran](https://github.com/mrjithendar/moks-labs/tree/3cf56dfd34c1/articles/learning-terraform-real-project-tools-repository) |
| Finished | 2026-12-27 07:03:31 UTC |
| Ran on | Ubuntu 24.04 |
| Took | 10.0 s |
| Tools | python3 3.12.3 |

## Command and output

```text
$ python3 test.py
Terraform v1.16.6
on linux_amd64
ok - terraform init works with only the built-in terraform_data (no provider download)
ok - init + plan of the two starter files shows Plan: 1 to add
ok - apply only writes a local state file
ok - a second run does nothing (declarative)
ok - terraform fmt -check passes on the suggested answers
ok - the module is not usable until terraform init is run again
ok - validate succeeds after init
ok - plan of the suggested answers shows 3 to add
ok - both outputs show (known after apply) in the plan
ok - plan -var environment=Prod stops with Invalid value for variable and the message
ok - environment=qa is accepted by the validation
ok - environment=qa-1 is accepted by the validation
ok - environment=1abc is rejected by the validation
ok - environment=aaaaaaaaaaaaaaaaaaaa is accepted by the validation
ok - environment=aaaaaaaaaaaaaaaaaaaaa is rejected by the validation
ok - environment=a_b is rejected by the validation
ok - for_each instances are addressed by key, e.g. label["web"]
ok - site_name output is practice-dev-site after apply
ok - service_labels maps service name to label
ok - second run of the answers changes nothing
ok - reordering a for_each list shows no changes
ok - removing a name deletes only that instance
ok - vars/terraform.tfvars in a subfolder is not loaded automatically: required variables are missing
ok - with -var-file=vars/terraform.tfvars the plan works
ok - the tfvars value is used
ok - environment validation rejects Demo
ok - availability_zones validation: one zone rejected with the message
ok - availability_zones validation: duplicate zones rejected with the message
ok - availability_zones validation: four zones rejected with the message
ok - availability_zones validation: three zones accepted
ok - a lifecycle precondition stops the plan for an unavailable zone
ok - a broken .tf file in a subfolder is never read
ok - the default is used when nothing else is set
ok - TF_VAR_environment overrides the default
ok - terraform.tfvars overrides TF_VAR_
ok - -var overrides terraform.tfvars
ok - *.auto.tfvars overrides terraform.tfvars
ok - -var-file overrides *.auto.tfvars
ok - a plain shell variable environment=... and vars/terraform.tfvars do nothing
ok - the Name tag becomes roboshop-vpc-demo
ok - common_tags has the standard tags and no Owner when userid is empty
ok - cidrsubnet(/16, 4, i) gives <address>/20 then <address>/20
ok - cidrsubnet(/16, 8, 240) gives <address>/24
ok - nat_count is the number of zones when single_nat_gateway is false
ok - Owner appears only when userid is set; single_nat_gateway gives nat_count 1
ok - count = 0 creates nothing for the optional resource
ok - count = var.flag ? 1 : 0 switches a resource on
ok - reordering a count list replaces the instances: -/+, must be replaced, known after apply
ok - a rename without a moved block looks like destroy and create
ok - with a moved block the plan says has moved, with no replacement
ok - a removed block with destroy = false plans to forget the object
ok - after apply the object is gone from state
ok - apply of a saved plan is refused once the state has changed
ok - terraform output hides a sensitive output
ok - output -json prints the sensitive value
ok - output -raw prints the sensitive value
ok - sensitive values are still stored in state
all checks passed
```

The test covers what its output lists. Addresses and names of machines are left out of the output.
