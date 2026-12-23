# Secrets in Terraform state

Puts a made-up value, `CANARY-7f3a91`, through a sensitive variable and looks for it in the plan, the state and the
outputs, then checks that an ephemeral value is refused. It uses `terraform_data` only, so there is no provider, account
or network. Write-only arguments of a real provider are **not** tested.

Run it with `python3 test.py`. It takes a few seconds.
