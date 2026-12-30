# Python error handling: causes, retries, a circuit breaker, timeouts, cancelling and clean-up

A small test for the article [Python error handling in production](https://jithendar.com/blog/python-error-handling).

It checks what the article says about Python, and about the rules it gives:

- `raise ... from exc` keeps the first error in the traceback, and `from None` hides it
- a retry stops after three attempts, never repeats a 400, and never repeats a call that may have worked
- the wait doubles up to eight seconds, is spread by 20%, and gives way to a `Retry-After` of at most 30 seconds
- one budget for a whole job turns 30 requests to a dead service into 5
- a circuit breaker opens after five failures, lets one probe through after 60 seconds, and survives a cancelled probe
- a step's own `TimeoutError` looks like the job's limit, and `asyncio.timeout().expired()` tells the two apart
- `except Exception` sees neither a cancel nor a stop that is a `BaseException`
- a file that is written next to the old one and renamed is never half written
- `gather()`, `gather(return_exceptions=True)` and `TaskGroup` each treat two failures and a slow call in their own way

The code here is written for this test, with a made-up tea shop. It follows the article's rules and isn't the article's own
code: the retry and the circuit breaker are small versions of the same ideas. The clock and the waits are faked there, so
nothing sleeps for a minute.

It doesn't test:

- HTTPX and FastAPI, so neither how an HTTP error is translated nor what an API answers
- a real network, a real server or a real outage
- the numbers that the article gives for its author's services

Run it with `python3 test.py`. It needs Python 3.11 or newer and nothing else.
