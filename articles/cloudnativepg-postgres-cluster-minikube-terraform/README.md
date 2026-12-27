# Terraform postgres_databases validations and tenant roles/databases local from the CloudNativePG article

Compares the commands and code of one article with what it says about them:

- Database names made of lower-case letters, digits and underscores that start with a letter, up to 48 characters, are accepted
- Names with capitals, a leading digit, a dash or more than 48 characters are refused with the article's error message
- app, postgres, streaming_replica, cnpg_pooler_pgbouncer, template0 and template1 are refused as reserved
- The postgres_tenants local gives each application a role with login, a connection limit that defaults to 50 and can be overridden, and a passwordSecret named db-<name>
- The same local gives each application a database owned by its own role with databaseReclaimPolicy retain

The files beside this one are all it runs.

Run it with `python3 test.py`. It takes about 2 minutes.
