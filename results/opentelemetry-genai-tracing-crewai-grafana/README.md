# CrewAI tracing: contextvars across run\_in\_executor, token sum, key filter and regex

**9 checks passed** in run 1.

| | |
| --- | --- |
| Article | [OpenTelemetry GenAI Tracing for CrewAI Agents in Jaeger and Grafana](https://jithendar.com/blog/opentelemetry-genai-tracing-crewai-grafana) |
| Test | [its files, as they ran](https://github.com/mrjithendar/moks-labs/tree/2bab7d5fb886/articles/opentelemetry-genai-tracing-crewai-grafana) |
| Finished | 2026-12-26 05:44:17 UTC |
| Ran on | Ubuntu 24.04 |
| Took | 1.0 s |
| Tools | python3 3.12.3 |

## Command and output

```text
$ python3 test.py
python 3.12.3
ok      run_in_executor does not copy contextvars: the worker thread sees no current span
ok      asyncio.to_thread copies the context into the worker thread
ok      copy_context() + run_in_executor(None, ctx.run, crew.kickoff) carries the span into the worker
ok      input_tokens includes cache-read and cache-write tokens
ok      cache read/write counts are still recorded separately
ok      a key-word filter (prompt/messages/response) drops gen_ai.response.model
ok      the same filter drops gen_ai.input.messages
ok      the other GenAI metadata keys survive the filter
ok      the delete_matching_keys regex matches numbered gen_ai.prompt/completion keys only
```

The test covers what its output lists. Addresses and names of machines are left out of the output.
