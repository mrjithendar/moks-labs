# Grafana sidecar multi-org dashboards: annotation, ConfigMap, values, prune and merge behaviour

**28 checks passed** in run 1.

| | |
| --- | --- |
| Article | [Grafana Sidecar Dashboards for Multiple Organizations: ConfigMaps as Code, One Provider per Org](https://jithendar.com/blog/grafana-sidecar-dashboards-multiple-organizations) |
| Test | [its files, as they ran](https://github.com/mrjithendar/moks-labs/tree/6c77bb96ab0b/articles/grafana-sidecar-dashboards-multiple-organizations) |
| Finished | 2026-12-26 06:26:09 UTC |
| Ran on | Ubuntu 24.04 |
| Took | 5.0 s |
| Tools | python3 3.12.3 |

## Command and output

```text
$ python3 test.py
3.12.3 python
v4.3.2+g8346aaa
Terraform v1.16.6
GNU bash, version 5.2.21(1)-release (x86_64-pc-linux-gnu)
ok - annotation is org/folder for a folder entry 
ok - annotation private/Jithendar.com 
ok - annotation is just the org for the landing page 
ok - directory table: 12 public + 9 private = 21 deployed 
ok - ConfigMap named dashboard-<uid> with <uid>.json key 
ok - labels for sidecar and prune present 
ok - grafana_folder annotation is public/Platform 
ok - a 900 KiB dashboard plus metadata stays under the 1 MiB ConfigMap limit 
ok - SCProvider is false so the chart's own provider is off 
ok - label grafana_dashboard pinned to value "1" (string) 
ok - sidecar watches only grafana-dashboards and only configmaps 
ok - <redacted> true, folderAnnotation grafana_folder 
ok - rbac.create is false 
ok - two providers: public and private 
ok - both providers say orgId 1 in the values file 
ok - each provider has its own path 
ok - providers poll every 30 s, folders from structure, read-only, deletion allowed 
ok - public/Platform lands in /tmp/dashboards/public/Platform 
ok - contract: assert sidecar['label'] in item['metadata']['labels'] 
ok - contract: assert sidecar['searchNamespace'] == render_configmaps.NAMESPACE 
ok - contract: assert sidecar['folderAnnotation'] in item['metadata']['annotations'] 
ok - contract: assert {f"{sidecar['folder']}/public", f"{sidecar['folder']}/private"} <= paths 
ok - prune removes only the live ConfigMap that is no longer wanted 
ok - an empty wanted list would delete every dashboard 
ok - Terraform merge moves only the public provider to the public org id 
ok - merge keeps the other provider fields 
ok - Helm replaces a list whole when merging values (no per-item patch) 
ok - control: Helm merges maps key by key 
failures: 0
```

The test covers what its output lists. Addresses and names of machines are left out of the output.
