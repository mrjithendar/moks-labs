# Does every model call of an agent leave a trace?

**Status:** not run yet. The files in `made-up/` are invented and only check the report program.

**Question:** when an agent's tool fails, its model is late, answers nonsense or its process dies, which model calls are
missing from the trace?

**What would count against the usual advice:** full coverage without wrapping the call, or a loss although the call is
wrapped and the spans are sent at once.

## Method

`agent.py` runs ten steps with a pretend model. The model writes each call to a list of its own before it answers, so
the number of calls never comes from the tracing. A call counts as traced only if its span is in the run's own trace.

| What changes | Values |
| --- | --- |
| How the call is recorded | `after-parsing`: a span once the answer could be used. `around-call`: a span around the call. `threads`: the same in worker threads. `threads-context`: the same, with the current span handed to the thread |
| Span processor | `batch` and `simple`, both with the SDK's default settings |
| Failure | none; at steps 4 and 8 a failed tool, a late model or an unreadable answer, each tried once more; or the process killed during its 7th call |

Every combination runs three times, 120 runs in all, each in a process of its own.

## Raw files

| File | One row is |
| --- | --- |
| `coverage.csv` | one run: calls the model counted, calls traced, spans in another trace, failed calls and failed spans, tokens used and tokens traced, steps finished |
| `sample.jsonl` | the spans of one run, `around-call` with `batch` and a late model |

`exit` is -9 for a killed process, as intended.

## Not tested

MOKS itself, CrewAI, LangGraph, Langfuse and a real model or collector. No sampling, streaming or async code. In worker
threads the number of calls before a kill can vary, so the denominator is counted again in each run.

## Repeat it

It needs Python 3.10 or newer and the packages in `requirements.txt`, in `/opt/moks-lab/opentelemetry-sdk-1.45.2` or in
the folder that `MOKS_LAB_OTEL` names. No model, key or network.

```bash
python3 test.py run out         # an estimated 3 minutes
python3 test.py recompute out   # the report, from the raw files
```

## Changes

- 2026-12-22: first version, before any run.
