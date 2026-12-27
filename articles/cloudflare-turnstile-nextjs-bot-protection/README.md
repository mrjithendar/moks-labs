# Turnstile server-side verification: fails closed, strict success check, check order

Compares the commands and code of one article with what it says about them:

- Test keys are used only outside production when no keys are set; in production the functions return undefined
- verifyTurnstile returns false without calling Siteverify when the secret or token is missing
- The Siteverify request is a POST with a form-encoded body of secret and response, and remoteip only when the IP is known
- The request uses AbortSignal.timeout(10000)
- Only success === true passes; the string "true", a missing field, a non-JSON answer, success false and a thrown fetch all fail
- submitContact validates input before Turnstile, skips Turnstile for signed-in users, and checks Turnstile before the rate limit and the insert

The files beside this one are all it runs.

Run it with `node test.mjs`. It takes about 1 minute.
