# Python error handling: causes, retries, a circuit breaker, timeouts, cancelling and clean-up

**38 checks passed** in run 2.

| | |
| --- | --- |
| Article | [Python error handling in production: what to retry, what to raise and what to clean up](https://jithendar.com/blog/python-error-handling) |
| Test | [its files, as they ran](https://github.com/mrjithendar/moks-labs/tree/67e1e99e8937/articles/python-error-handling) |
| Finished | 2026-12-30 08:20:21 UTC |
| Ran on | Ubuntu 24.04 |
| Took | 5.0 s |
| Tools | python3 3.12.3 |

## Command and output

```text
$ python3 test.py
python 3.12.3
ok from exc: the traceback shows both errors 
ok from exc: it calls the first one the direct cause 
ok from None: only the last error is left 
ok two answers of 503 and then a good one: the third attempt succeeds 
ok 503 for ever: three attempts in total, and the last error is raised as it is 
ok a 400 is sent once 
ok a timeout is sent again when a second call does no harm 
ok a timeout is sent once when the first call may have worked 
ok a 429 is sent again also then: it was refused before any work was done 
ok the wait doubles and stops at eight seconds: 1, 2, 4, 8, 8, 8 
ok jitter spreads a wait of 2 s from 1.6 to 2.4 s 
ok Retry-After of 2 s wins, and one of a day is ignored 
ok ten calls to a dead shop without a budget: 30 requests 
ok the same job with three retries in all: 5 requests, then it ends 
ok five failures open the circuit, and the sixth call is not sent 
ok after 59 seconds still nothing is sent 
ok after 60 seconds exactly one probe is sent 
ok a failed probe opens the circuit for another 60 seconds 
ok a good probe closes it 
ok a 400 counts as a sign of life: four failures, a 400 and two failures leave it closed 
ok a cancelled probe doesn't block the circuit 
ok asyncio.wait_for() raises the built-in TimeoutError 
ok wait_for and except TimeoutError blame the job's limit for a step that gave up after 0.05 s 
ok asyncio.timeout() and expired() tell the two apart 
ok CancelledError is a direct subclass of BaseException 
ok a cancel passes except Exception, and finally still runs 
ok a stop that is an Exception ends in the step's fallback 
ok a stop that is a BaseException gets through 
ok a return in finally throws the exception away 
not checked: the compiler's warning about it needs Python 3.14
ok pour_in_place, cut by ConnectionError: half a file is left 
ok pour_beside, cut by ConnectionError: the old file is whole, and nothing else is left 
ok pour_in_place, cut by KeyboardInterrupt: half a file is left 
ok pour_beside, cut by KeyboardInterrupt: the old file is whole, and nothing else is left 
ok pour_in_place, cut by CancelledError: half a file is left 
ok pour_beside, cut by CancelledError: the old file is whole, and nothing else is left 
ok gather() shows the first error only, and the slow call runs on 
ok gather(return_exceptions=True) gives all results and errors in one list 
ok TaskGroup with except* sorts the errors by type, and the slow call is cancelled 
all statements hold
```

The test covers what its output lists. Addresses and names of machines are left out of the output.
