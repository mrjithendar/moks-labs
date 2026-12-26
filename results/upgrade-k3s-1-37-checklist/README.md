# k3s upgrade checklist: jq policy filter, config file, tar backup and fatal count

**16 checks passed** in run 1.

| | |
| --- | --- |
| Article | [Upgrade k3s to 1.37: a pre- and post-upgrade checklist](https://jithendar.com/blog/upgrade-k3s-1-37-checklist) |
| Test | [its files, as they ran](https://github.com/mrjithendar/moks-labs/tree/68f13130fe12/articles/upgrade-k3s-1-37-checklist) |
| Finished | 2026-12-26 06:43:58 UTC |
| Ran on | Ubuntu 24.04 |
| Took | 0.0 s |
| Tools | python3 3.12.3 |

## Command and output

```text
$ python3 test.py
GNU bash, version 5.2.21(1)-release (x86_64-pc-linux-gnu)
jq-1.7
yq (https://github.com/mikefarah/yq/) version v4.55.1
tar (GNU tar) 1.35
ok jq filter runs without error
ok explicit Fail + paramKind is listed as 'name  params: Kind'
ok missing failurePolicy counts as Fail and is listed
ok failurePolicy Ignore is not listed
ok policy without paramKind is not listed
ok exactly two policies listed
ok printf command creates the 90-no-vap.yaml file
ok file has the expected two lines of YAML
ok yq reads the first list item as disable-admission-plugins=ValidatingAdmissionPolicy
ok the list has exactly one entry
ok tar command makes k3s-backup-<date>.tar.gz
ok archive holds the db folder with state.db and the token
ok grep -c counts two fatal lines
ok grep -c prints 0 when there are no fatal lines
ok Gatekeeper value defaultCreateVAPForTemplates parses as false
ok Gatekeeper value defaultCreateVAPBindingForConstraints parses as false
failures: 0
```

The test covers what its output lists. Addresses and names of machines are left out of the output.
