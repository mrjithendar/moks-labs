# check-settings.sh output and capability decoding match the article

**10 checks passed** in run 1.

| | |
| --- | --- |
| Article | [Kubernetes securityContext: what each setting blocks, what it breaks and the fix](https://jithendar.com/blog/kubernetes-security-context) |
| Test | [its files, as they ran](https://github.com/mrjithendar/moks-labs/tree/4777ca8f2fe8/articles/kubernetes-security-context) |
| Finished | 2026-12-26 14:14:26 UTC |
| Ran on | Ubuntu 24.04 |
| Took | 1.0 s |
| Tools | python3 3.12.3 |

## Command and output

```text
$ python3 test.py
python 3.12.3 | shell: /usr/bin/dash
dash found
ok      hardened web container: script prints the output shown in the article
ok      busybox with no security context: script prints the output shown in the article
ok      CapEff 00000000a80425fb decodes to exactly 14 capabilities
ok      script removes the test file it created
ok      labels are padded so values start in the same column
ok      mask 00000000a80435fb shows NET_ADMIN in addition to the 14 defaults
ok      CapEff 0 and CapBnd 0000000000000400: none in use, limit is NET_BIND_SERVICE
ok      uid 10001 with gid 0 prints as in the article's 'id' example (gid=0)
ok      non-zero uid_map is shown as own namespace with the node uid
ok      permission error (not read-only) gives 'not writable by this user, but not read-only'
failures: 0
```

The test covers what its output lists. Addresses and names of machines are left out of the output.
