# Does every model call of an agent leave a trace?

**Passed** in run 2.

| | |
| --- | --- |
| Article | [Observability for MOKS: Logging, Distributed Tracing, and AI Agent Monitoring](https://jithendar.com/blog/moks-observability-logging-tracing-ai-agent-monitoring) |
| Test | [its files, as they ran](https://github.com/mrjithendar/moks-labs/tree/e714ed29d070/llm-trace-coverage) |
| Finished | 2026-12-25 17:10:03 UTC |
| Ran on | Ubuntu 24.04 |
| Took | 32.0 s |
| Tools | python3 3.12.3 |

## Command and output

```text
$ python3 test.py recompute out
date: 2026-12-25
system: Ubuntu 24.04.5 LTS, x86_64
python: 3.12.3
opentelemetry-sdk: 1.45.2, default settings of both span processors
trials: 3

Model calls found in the run's own trace / calls the model counted
  recorded         processor          none    tool-error       timeout     malformed        killed
  after-parsing    batch             30/30         36/36         30/36         30/36          0/21
  after-parsing    simple            30/30         36/36         30/36         30/36         18/21
  around-call      batch             30/30         36/36         36/36         36/36          0/21
  around-call      simple            30/30         36/36         36/36         36/36         18/21
  threads          batch              0/30          0/36          0/36          0/36          0/20
  threads          simple             0/30          0/36          0/36          0/36          0/21
  threads-context  batch             30/30         36/36         36/36         36/36          0/21
  threads-context  simple            30/30         36/36         36/36         36/36          9/20

Calls whose span is in another trace
  recorded         processor          none    tool-error       timeout     malformed        killed
  after-parsing    batch                 0             0             0             0             0
  after-parsing    simple                0             0             0             0             0
  around-call      batch                 0             0             0             0             0
  around-call      simple                0             0             0             0             0
  threads          batch                30            36            36            36             0
  threads          simple               30            36            36            36             9
  threads-context  batch                 0             0             0             0             0
  threads-context  simple                0             0             0             0             0

Tokens in the trace, share of the tokens used
  recorded         processor          none    tool-error       timeout     malformed        killed
  after-parsing    batch            100.0%        100.0%         86.1%         83.2%          0.0%
  after-parsing    simple           100.0%        100.0%         86.1%         83.2%         87.7%
  around-call      batch            100.0%        100.0%         86.1%        100.0%          0.0%
  around-call      simple           100.0%        100.0%         86.1%        100.0%         87.7%
  threads          batch              0.0%          0.0%          0.0%          0.0%          0.0%
  threads          simple             0.0%          0.0%          0.0%          0.0%          0.0%
  threads-context  batch            100.0%        100.0%         86.1%        100.0%          0.0%
  threads-context  simple           100.0%        100.0%         86.1%        100.0%         45.5%

Failed calls marked as failed / failed calls
  recorded         processor          none    tool-error       timeout     malformed        killed
  after-parsing    batch               0/0           0/0           0/6           0/0           0/0
  after-parsing    simple              0/0           0/0           0/6           0/0           0/0
  around-call      batch               0/0           0/0           6/6           0/0           0/0
  around-call      simple              0/0           0/0           6/6           0/0           0/0
  threads          batch               0/0           0/0           0/6           0/0           0/0
  threads          simple              0/0           0/0           0/6           0/0           0/0
  threads-context  batch               0/0           0/0           6/6           0/0           0/0
  threads-context  simple              0/0           0/0           6/6           0/0           0/0

Steps the agent finished / steps (10 a run)
  recorded         processor          none    tool-error       timeout     malformed        killed
  after-parsing    batch             30/30         30/30         30/30         30/30          0/30
  after-parsing    simple            30/30         30/30         30/30         30/30          0/30
  around-call      batch             30/30         30/30         30/30         30/30          0/30
  around-call      simple            30/30         30/30         30/30         30/30          0/30
  threads          batch             30/30         30/30         30/30         30/30          0/30
  threads          simple            30/30         30/30         30/30         30/30          0/30
  threads-context  batch             30/30         30/30         30/30         30/30          0/30
  threads-context  simple            30/30         30/30         30/30         30/30          0/30

Raw files (SHA-256)
  coverage.csv  cf4140372a1ec89ae19b9ad3fce7601a964b103a272c8855fce7169f74310815
  sample.jsonl  fa564911b77ade21394f372633bd05889b72e2581ecd010a791e9a0b4027c209

A small made-up agent, not MOKS itself. Not tested: a collector, sampling, streaming answers, async code.
```

The test covers what its output lists. Addresses and names of machines are left out of the output.
