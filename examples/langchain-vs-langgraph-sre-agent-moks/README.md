# A small investigation agent on LangGraph

Code for [LangChain vs LangGraph for an SRE agent: what MOKS actually uses](https://jithendar.com/blog/langchain-vs-langgraph-sre-agent-moks).
It looks into a crashing service in a made-up cluster. A scripted stand-in plays the model, so it runs without a key or a cluster.

| File | What it holds |
| --- | --- |
| `graph.py` | The LangGraph state machine: the loop between `plan` and `act`, its limits, and the way out when the model fails |
| `tools.py` | Read-only tools, the one `Executor` that every call goes through, and the same tools wrapped for LangChain |
| `planner.py` | The scripted stand-in, one that always fails, and one for any LangChain chat model |
| `queue.sql` | How several workers share a queue in PostgreSQL |
| `tests/` | What must hold: scope, limits, and no claim without evidence |

## Try it

```bash
pip install -r requirements.txt
python main.py model     # the scripted model proposes the calls
python main.py broken    # it fails, and fixed rules finish the job
python main.py rules     # no model at all
python -m unittest discover -s tests
```

In the first run, look at what is missing from the report. The model also said that the database is slow, but it named no
evidence that exists, so the line was dropped. It asked for `kube-system` too, and was refused.

## With a real model

```python
from langchain_anthropic import ChatAnthropic   # or any other LangChain chat model
from planner import from_chat_model

report = await investigate("Why does payments keep restarting?", "shop", from_chat_model(ChatAnthropic(model="<model>")))
```

The evidence then goes to that provider. Take secrets out of logs before you connect a real cluster.

## What differs from the article

The graph has five steps instead of eight, the cluster is made up, and budgets, redaction, users and the database aren't here.
`verified` shows that a claim names evidence from this run. It doesn't show that the claim is true.
