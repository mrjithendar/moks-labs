# cert-manager renewal

Runs cert-manager's own controller and webhook against a small Kubernetes and watches what they do when a certificate is due:
the renewal time for each setting, the new request and key at that moment, `cmctl renew`, the waits after failures, what is
refused, and renewal windows.

**No clock is changed and no hours are waited for.** The test plays the certificate authority for its own issuer and chooses
the dates, so a 90-day certificate is issued with an age of almost 60 days and comes due while the test looks on. For the
waits of 1 to 32 hours it moves the recorded time of the failure back to a few seconds before the wait ends, and measures
when cert-manager asks again. The article's own certificate is signed by a CA issuer under the name it uses.

The first runs contradicted the article in two places (`differs` in the report below). The article was corrected on December 26,
2026, so these checks now hold for it:

- A certificate as short as `renewBefore`, or shorter, isn't due at once. cert-manager ignores the value then and renews at
  two thirds. The loop is real for a certificate that lives only a little longer than `renewBefore`.
- An ECDSA key without a size has 384 bits since cert-manager v1.22.0. Up to v1.21 it was 256.

**Not** tested: Let's Encrypt or any ACME issuer (Order, Challenge, rate limits), whether a web server loads the new Secret,
and an upgrade from a version before v1.18.

Run it with `python3 test.py`, or name parts of it: `python3 test.py trap keys`. It needs `kubectl` and `openssl`. It downloads Kubernetes v1.37.4, etcd v3.6.7, cert-manager v1.22.0 and
cmctl v2.7.0 into a temporary folder (`programs.py`) and
removes them at the end, so nothing stays installed.

What it printed on December 26, 2026, on a GitHub machine in the lab desktop's own image: [the report](results/report-2026-12-26.txt).
