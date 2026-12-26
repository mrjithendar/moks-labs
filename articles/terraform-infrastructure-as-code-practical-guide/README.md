# Terraform plan/apply loop, state, validation and version constraint behaviour with terraform_data

Compares the commands and code of one article with what it says about them:

- init reports the built-in provider and succeeds, with no download
- plan -out saves a plan showing + create and 'Plan: 1 to add', and does not change anything by itself
- apply of the saved plan creates the resource and state list prints terraform_data.demo
- a second plan prints 'No changes. Your infrastructure matches the configuration.' after a 'Refreshing state...' line
- a variable validation rule rejects 'qa' with the article's error text, the rule location main.tf:5,3-13, and exit code 1
- without a state entry, Terraform plans to create the resource again
- an unsatisfied required_version stops plan
- a satisfied required_version of '>= 1.10, < 2.0' lets plan proceed

The files beside this one are all it runs.

Run it with `python3 test.py`. It takes about 2 minutes.
