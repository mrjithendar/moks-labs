# Trivy vs Grype article: compare.py counts, version normalising and output format

Compares the commands and code of one article with what it says about them:

- compare.py prints 'both', 'only Trivy' and 'only Grype' counts for findings keyed by CVE, package name and version
- The version prefixes go, v and 0: are removed so the same finding in both reports matches
- The same finding in several result rows counts once
- A vendor advisory that holds several CVEs is not split, so it shows up as differences
- Findings found by only one scanner are printed as tab-separated lines, tool first, sorted
- Reports with no Results or no Vulnerabilities do not break the script

The files beside this one are all it runs.

Run it with `python3 test.py`. It takes about 1 minute.
