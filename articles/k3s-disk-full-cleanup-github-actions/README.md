# k3s disk cleanup: jq unused-image filter, prune retry logic, pod loop, masking, YAML

Compares the commands and code of one article with what it says about them:

- The jq filter lists only images no container uses (matched by imageRef or image name), skips pinned images, sorts by size descending and names images by tag, then digest, then id
- The node script runs k3s crictl --timeout 10m rmi --prune and counts the Deleted lines
- It goes round a second time only when the first pass printed something other than Deleted lines, and adds up both counts
- It calls journalctl --vacuum-size=200M and apt-get clean, and prints the stated error line when either fails
- The pod step lists Failed then Succeeded pods in a dry run and deletes with --wait=false only when APPLY is true
- The masking pipeline emits ::add-mask:: for every ExternalIP and InternalIP address and not for other address types
- The workflow snippet has the 30 0 * * * cron (06:00 IST), the two dispatch inputs with their defaults, and non-cancelling concurrency
- The kubelet drop-in sets 75, 65 and 168h (one week)

The files beside this one are all it runs.

Run it with `python3 test.py`. It takes about 1 minute.
