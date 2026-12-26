# CrewAI tracing: contextvars across run_in_executor, token sum, key filter and regex

Compares the commands and code of one article with what it says about them:

- loop.run_in_executor does not copy contextvars into the worker thread, so a span opened there has no parent
- asyncio.to_thread copies the context into the worker thread
- contextvars.copy_context() with ctx.run passed to run_in_executor carries the current span into the worker thread
- gen_ai.usage.input_tokens in the article's snippet is input plus cache-read plus cache-write tokens, and the cache keys stay separate
- a redaction filter on the key words prompt, messages or response also drops gen_ai.response.model
- the Collector regex matches the numbered gen_ai.prompt.N.* and gen_ai.completion.N.* keys and nothing else listed

The files beside this one are all it runs.

Run it with `python3 test.py`. It takes about 1 minute.
