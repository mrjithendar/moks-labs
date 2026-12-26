# Helm lint, template, schema, test-hook and flag statements checked offline

Compares the commands and code of one article with what it says about them:

- helm lint prints [ERROR] and fails for a broken template
- helm lint prints [WARNING] for a chart without templates, and --strict makes that fail
- the lint loop over ci/*-values.yaml with --kube-version and -f works
- helm template renders, and --api-versions (repeated or comma-separated) and --kube-version change Capabilities
- a chart guard makes helm template fail with an execution error
- a test hook is rendered by helm template, and --skip-tests leaves it out
- helm template --dry-run=server fails without a cluster, and a bare --dry-run acts as client with a deprecation notice
- values.schema.json is enforced by lint and template, and --skip-schema-validation disables it
- from Helm 4.3.3 / 3.22.2 a schema $ref to a file address fails lint and template
- the flags the article names exist in helm lint/template/install/test help

The files beside this one are all it runs.

Run it with `python3 test.py`. It takes about 2 minutes.
