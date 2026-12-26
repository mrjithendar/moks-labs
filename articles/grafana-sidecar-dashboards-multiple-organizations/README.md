# Grafana sidecar multi-org dashboards: annotation, ConfigMap, values, prune and merge behaviour

Compares the commands and code of one article with what it says about them:

- An entry's annotation is org/folder when it has a folder, otherwise just the org
- Each rendered ConfigMap carries the sidecar label, the grafana_folder annotation and the managed-by label, and is named dashboard-<uid>
- With folder /tmp/dashboards the annotation public/Platform lands in /tmp/dashboards/public/Platform
- A 900 KiB dashboard in a ConfigMap stays under the 1 MiB limit
- The deployed counts add up to 21 (12 public, 9 private)
- The values file sets SCProvider false, pinned label value 1, one namespace, configmap only, folderAnnotation, skipReload, rbac off
- Both providers use orgId 1 in the values, have separate paths, poll every 30 s and use foldersFromFilesStructure
- The article's four contract-test assertions hold against the rendered item and the values
- The prune lines remove only live ConfigMaps missing from wanted, and an empty wanted list would remove everything
- The Terraform merge moves only the public provider to the public org id
- Helm replaces lists whole when merging values
- Both providers are the only ones of the chart (rbac.create false, no chart provider)

The files beside this one are all it runs.

Run it with `python3 test.py`. It takes about 1 minute.
