# Terraform plan/apply loop, state, validation and version constraints with terraform\_data

**23 checks passed** in run 1.

| | |
| --- | --- |
| Article | [Terraform Infrastructure as Code: State, Versions and the Plan-Apply Loop](https://jithendar.com/blog/terraform-infrastructure-as-code-practical-guide) |
| Test | [its files, as they ran](https://github.com/mrjithendar/moks-labs/tree/d16dd7314307/articles/terraform-infrastructure-as-code-practical-guide) |
| Finished | 2026-12-26 07:21:55 UTC |
| Ran on | Ubuntu 24.04 |
| Took | 3.0 s |
| Tools | python3 3.12.3 |

## Command and output

```text
$ python3 test.py
{
  "terraform_version": "1.16.6",
  "platform": "linux_amd64",
  "provider_selections": {},
  "terraform_outdated": false
}
terraform version 1.16.6
Initializing the backend...

Initializing provider plugins...
- terraform.io/builtin/terraform is built in to Terraform

Terraform has been successfully initialized!

You may now begin working with Terraform. Try running "terraform plan" to see
any changes that are required for your infrastructure. All Terraform commands
should now work.

If you ever set or change modules or backend configuration for Terraform,
rerun this command to reinitialize your working directory. If you forget, other
commands will detect it and remind you to do so if necessary.

Terraform used the selected providers to generate the following execution
plan. Resource actions are indicated with the following symbols:
  + create

Terraform will perform the following actions:

  # terraform_data.demo will be created
  + resource "terraform_data" "demo" {
      + id     = (known after apply)
      + input  = "hello"
      + output = (known after apply)
    }

Plan: 1 to add, 0 to change, 0 to destroy.

─────────────────────────────────────────────────────────────────────────────

Saved the plan to: tfplan

To perform exactly these actions, run the following command to apply:
    terraform apply "tfplan"
terraform_data.demo: Creating...
terraform_data.demo: Creation complete after 0s [id=7cb143ff-4bd4-b05b-1744-84693b3af6f5]

Apply complete! Resources: 1 added, 0 changed, 0 destroyed.
terraform_data.demo

ok   step 1 commands all succeed
ok   init says the terraform provider is built in
ok   init says Terraform has been successfully initialized
ok   plan shows the + create symbol
ok   plan shows terraform_data.demo will be created
ok   plan summary: 1 to add, 0 to change, 0 to destroy
ok   plan -out writes the plan and prints the apply command
ok   apply of saved plan creates the resource
ok   apply complete: 1 added, 0 changed, 0 destroyed
ok   state list prints terraform_data.demo as last line
ok   plan -out alone creates nothing (no resource in state, no state file)
--- second plan
terraform_data.demo: Refreshing state... [id=7cb143ff-4bd4-b05b-1744-84693b3af6f5]

No changes. Your infrastructure matches the configuration.

Terraform has compared your real infrastructure against your configuration
and found no differences, so no changes are needed.
--- bad input

Planning failed. Terraform encountered an error while generating this plan.


Error: Invalid value for variable

  on main.tf line 1:
   1: variable "environment" {
    ├────────────────
    │ var.environment is "qa"

environment must be dev, staging or prod.

This was checked by the validation rule at main.tf:5,3-13.
exit code: 1

ok   second plan prints a Refreshing state line
ok   second plan says No changes. Your infrastructure matches the configuration.
ok   bad input: Planning failed message
ok   bad input: Error: Invalid value for variable
ok   bad input: names the offending value var.environment is "qa"
ok   bad input: shows the custom error message
ok   bad input: names the validation rule at main.tf:5,3-13
ok   bad input: exit code is 1
ok   with no record in state, plan wants to create the resource again
ok   unsatisfied required_version: plan does not proceed
ok   unsatisfied required_version: state operation does not proceed
ok   required_version ">= 1.10, < 2.0" accepts installed 1.16.6 (in range: True)
failures: 0
```

The test covers what its output lists. Addresses and names of machines are left out of the output.
