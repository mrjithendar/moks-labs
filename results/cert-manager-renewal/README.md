# cert-manager: when a certificate is renewed, with which key, and how long it waits after a failure

**42 checks passed** in run 4.

| | |
| --- | --- |
| Article | [How cert-manager renews a certificate: time, keys, retries](https://jithendar.com/blog/how-does-cert-manager-renew-certificate-bztt) |
| Test | [its files, as they ran](https://github.com/mrjithendar/moks-labs/tree/b57e0905642e/cert-manager-renewal) |
| Finished | 2026-12-26 05:21:14 UTC |
| Ran on | Ubuntu 24.04 |
| Took | 89.0 s |
| Tools | python3 3.12.3 |

## Command and output

```text
$ python3 test.py
Downloaded for this run, each against a fixed SHA-256, and removed at its end: etcd, kube-apiserver, cert-manager-controller, cert-manager-webhook, cmctl, cert-manager.yaml.
Kubernetes v1.37.4: an API server and its store on this machine, without nodes or containers.
cert-manager v1.22.0: its controller and webhook as local programs.

The renewal time
ok      article  a 90-day certificate is due at day 60, 60, 75 and 67.5 for the table's four settings
ok      article  a 60-minute one after 50 minutes with renewBefore: 10m, and after 45 with 25 percent
ok      article  the issued lifetime counts, not the requested one
        Lifetime, setting, and when the renewal is due after notBefore:
        | 90 days  nothing set                          60 days
        | 90 days  renewBefore: 720h                    60 days
        | 90 days  renewBefore: 360h                    75 days
        | 90 days  renewBeforePercentage: 25            67.5 days
        | 1 h      renewBefore: 10m                     50 min
        | 1 h      renewBeforePercentage: 25            45 min
        | 30 days  duration: 2160h, but 30 days issued  20 days

When the renewal time arrives
ok      article  nothing happens before it: one request, and the certificate stays
ok      article  at that time cert-manager makes a new CertificateRequest by itself
        The renewal was due, and the new request was there:
        | 05:20:34  and  05:20:34 (UTC)
ok      article  until it is signed, Issuing is True and the Secret keeps the old certificate and key
ok      open     Ready stays True in that time
ok      open     the new key waits in a Secret of its own, which status.nextPrivateKeySecretName names
ok      article  once signed, the same Secret holds a new certificate and, by default, a new key: the one that waited
ok      article  notBefore and renewalTime move forward, and the revision goes up by one
ok      article  with rotationPolicy: Never the certificate is new and the key stays
ok      article  one old request at most is kept by default; revisionHistoryLimit: 3 keeps both
ok      article  the spec of a CertificateRequest can't be changed

The key
ok      article  without a size, an RSA key has 2048 bits; the encoding is PKCS1
ok      article  without a size, an ECDSA key has 384 bits
        The keys in the Secrets:
        | rsa      rsa private key, private-key: [redacted] bit, 2 primes)
        | ecdsa    ec private key, private-key: [redacted] bit)
        | ed25519  private key, ed25519 private-key
ok      article  Never with a key of the wrong kind: a warning, no new certificate, and the Secret stays
        The warning:
        | CannotRegenerateKey: User intervention required: existing private key in Secret "fixed-tls" does not match requirements on Certificate resource, mismatching fields: [spec.privateKey.algorithm], but cert-manager cannot create new private key as the Certificate's .spec.privateKey.rotationPolicy is set to 'Never'. To allow cert-manager to create a new private key you can set .spec.privateKey.rotationPolicy to 'Always' (this will result in the private key being regenerated every time a cert is renewed) 

The article's certificate, and a forced renewal
ok      article  the article's Certificate is accepted as it stands
ok      article  it is issued for 90 days and due at day 60
ok      article  the article's kubectl command prints the three times
ok      article  cmctl renew makes a new CertificateRequest, although nothing was due
        cmctl renew app-example-com -n default
        | Manually triggered issuance of Certificate default/app-example-com
ok      article  Ready is True again, and notBefore and renewalTime moved forward
ok      article  certificate and key in the Secret are new
ok      article  cmctl status certificate shows the times and the request
ok      open     an issuer that isn't ACME makes no Order and no Challenge

When issuing fails
ok      article  a failed renewal doesn't touch the Secret, and status.lastFailureTime is set
ok      open     Ready stays True after it: only lastFailureTime and Issuing tell
ok      article  the wait is 1, 2, 4, 8, 16 and 32 hours after 1 to 6 failures, and stays at 32
        From the recorded failure to the next request (this test moved the record back, to a few seconds before the wait ends):
        | 1 failed: 1:00:00
        | 2 failed: 2:00:00
        | 3 failed: 4:00:01
        | 4 failed: 8:00:01
        | 5 failed: 16:00:01
        | 6 failed: 1 day, 8:00:01
        | 7 failed: 1 day, 8:00:01
        | 9 failed: 1 day, 8:00:00
ok      article  each further failure counts up, so the next wait is twice as long
ok      open     cmctl renew doesn't wait: with 6 failures and 32 hours to go, it tries at once
ok      article  a success clears lastFailureTime
ok      open     and the number of failures

renewBefore and a shorter certificate
ok      article  for a certificate as short as renewBefore, or shorter, renewBefore is ignored and it renews at two thirds
        With renewBefore: 720h (30 days), the renewal is due after notBefore:
        | 20 days issued: 13.33 days
        | 30 days issued: 20 days
ok      article  a certificate that lives only a little longer than renewBefore is renewed in a loop
        A certificate that lives 3 seconds longer than renewBefore:
        | 4 requests in 9 s

What cert-manager refuses
ok      article  a duration under 1 hour, a renewBefore under 5 minutes, 0 and 100 percent, both fields together, no name
ok      article  the limits themselves are accepted: 1 hour, 5 minutes, 1 and 99 percent
ok      article  a renewBefore as long as the requested duration is refused, so the trap needs an issuer that shortens
        The answers:
        | duration: 59m: spec.duration: Invalid value: 3540000000000: certificate duration must be greater than 1h0m0s
        | renewBefore: 4m: spec.renewBefore: Invalid value: 240000000000: certificate renewBefore must be greater than 5m0s
        | renewBefore
…
```

The test covers what its output lists. Addresses and names of machines are left out of the output.
