# Helm resourceGroup guard rejects typos and lets valid groups render

Compares the commands and code of one article with what it says about them:

- The helper accepts every listed resource group name and 'all'
- A typo in resourceGroup makes the render fail with the message 'resourceGroup "..." is not a resource group; see docs/ARGOCD_APP_SPLIT.md'
- Without the fail, a typo in resourceGroup renders zero objects and no error

The files beside this one are all it runs.

Run it with `python3 test.py`. It takes about 1 minute.
