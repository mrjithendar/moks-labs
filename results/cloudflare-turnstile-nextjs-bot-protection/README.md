# Turnstile server-side verification: fails closed, strict success check, check order

**27 checks passed** in run 1.

| | |
| --- | --- |
| Article | [How I Implemented Cloudflare Turnstile on jithendar.com](https://jithendar.com/blog/cloudflare-turnstile-nextjs-bot-protection) |
| Test | [its files, as they ran](https://github.com/mrjithendar/moks-labs/tree/5b7e0e73700a/articles/cloudflare-turnstile-nextjs-bot-protection) |
| Finished | 2026-12-27 07:00:25 UTC |
| Ran on | Ubuntu 24.04 |
| Took | 1.0 s |
| Tools | python3 3.12.3 |

## Command and output

```text
$ node test.mjs
node v26.15.0
ok      outside production with no keys, the always-pass test keys apply
ok      configured keys win over the test keys
ok      in production with no keys both functions return undefined
ok      missing token returns false
ok      missing token does not call Siteverify
ok      missing secret (production, no keys) returns false
ok      missing secret does not call Siteverify
ok      success:true from Siteverify passes
ok      request is a POST
ok      body is form-encoded (URLSearchParams) with secret and response
ok      remoteip is sent when the IP is known
ok      remoteip is left out when the IP is unknown
ok      timeout is AbortSignal.timeout(10_000)
ok      the signal is passed to fetch
ok      fails closed: success false
ok      fails closed: success is the string "true"
ok      fails closed: success field missing
ok      fails closed: non-JSON error page
ok      fails closed: fetch throws
ok      invalid fields are refused (400) before Turnstile is asked
ok      a rejected token gives 400 and nothing is inserted
ok      a missing token gives 400 and nothing is inserted
ok      a valid token goes Turnstile, then rate limit, then insert
ok      a signed-in visitor skips Turnstile
ok      3 messages per hour per email blocks the 4th, after Turnstile
ok      100 messages per hour site-wide blocks further ones
ok      a closed contact form gives 403 before anything else
all checks ok
```

The test covers what its output lists. Addresses and names of machines are left out of the output.
