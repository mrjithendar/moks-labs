# Terraform practice project: variables, validation, precedence, for_each, moved, removed and stale plans

Compares the commands and code of one article with what it says about them:

- The practice project initialises with only terraform_data and plans 1 to add, then 3 to add with the suggested answers
- A second run changes nothing, and apply writes a local terraform.tfstate
- The validation on environment rejects Prod with Invalid value for variable and the given message
- Variable precedence: default, TF_VAR_, terraform.tfvars, auto.tfvars, -var-file and -var; a plain shell variable and vars/terraform.tfvars are not loaded
- The article's variable validations (availability_zones) and the precondition stop the plan
- merge, cidrsubnet and the conditional nat_count give the values the article states
- for_each keeps its keys when the list is reordered, while count with a list position replaces instances on reorder
- A sensitive output is hidden on screen but printed by output -json and -raw and stored in state
- A moved block avoids replace and a removed block with destroy=false forgets the object
- A saved plan is refused after the state changed

The files beside this one are all it runs.

Run it with `python3 test.py`. It takes about 4 minutes.
