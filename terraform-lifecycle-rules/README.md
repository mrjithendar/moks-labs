# Terraform lifecycle rules

Runs `prevent_destroy`, `create_before_destroy` and `ignore_changes` on `terraform_data` and compares plan, apply and state
with what the article says. It also prints what the article asks the reader to note: the error text, the plan's symbol and
the order of a replacement.

There is no provider, account or network. **Not** tested: AWS resources, names that collide there (a folder stands in for
an object with a unique name), and drift that somebody makes in a real object.

Run it with `python3 test.py`. It needs `terraform` and takes about ten seconds.
